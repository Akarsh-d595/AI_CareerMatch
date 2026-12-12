from typing import Optional

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import (
    CandidateProfile,
    Certification,
    Education,
    ExtractedSkill,
    Project,
    Resume,
    WorkExperience,
)
from app.services.document_extractor import (
    ExtractedDocument,
    extract_text_from_file,
    process_upload_and_extract,
)
from app.services.nlp_pipeline import detect_sections, parse_resume_structure
from app.services.regex_extractor import extract_regex_entities
from app.services.skill_extractor import extract_skills_from_text

logger = get_logger("resume_processor")


def _apply_parsed_resume(
    db: Session,
    resume: Resume,
    candidate: CandidateProfile,
    raw_text: str,
    extraction_method: str,
) -> Resume:
    """Run regex, NLP, section detection, and skill extraction, then persist results."""
    sections = detect_sections(raw_text)
    regex_entities = extract_regex_entities(raw_text, sections.get("work_experience", ""))
    parsed = parse_resume_structure(raw_text, regex_entities)
    skills = extract_skills_from_text(db, raw_text)

    resume.extraction_method = extraction_method
    resume.raw_text = raw_text
    resume.sections_json = parsed["sections"]
    resume.regex_entities_json = regex_entities
    resume.nlp_entities_json = parsed["nlp_features"]
    resume.parse_status = "completed"
    resume.parse_error = None

    # Update candidate fields conservatively without inventing missing values
    if parsed["full_name"] != "Unknown" or candidate.full_name in {"", "Unknown"}:
        candidate.full_name = parsed["full_name"] if parsed["full_name"] != "Unknown" else candidate.full_name
    if regex_entities.get("emails"):
        candidate.email = candidate.email or regex_entities["emails"][0]
    if regex_entities.get("phones"):
        candidate.phone = regex_entities["phones"][0]
    if parsed.get("location"):
        candidate.location = parsed["location"]
    if regex_entities.get("linkedin_url"):
        candidate.linkedin_url = regex_entities["linkedin_url"]
    if regex_entities.get("github_url"):
        candidate.github_url = regex_entities["github_url"]
    if regex_entities.get("portfolio_url"):
        candidate.portfolio_url = regex_entities["portfolio_url"]
    if parsed.get("headline"):
        candidate.headline = parsed["headline"]
    if parsed.get("summary"):
        candidate.summary = parsed["summary"]
    if regex_entities.get("years_of_experience") is not None:
        candidate.total_experience_years = regex_entities["years_of_experience"]
        candidate.experience_evidence = regex_entities.get("experience_evidence")
    candidate.achievements_json = parsed.get("achievements", [])
    candidate.uncertain_fields_json = parsed.get("uncertain_fields", [])

    # Replace auto-extracted skills while preserving user-verified manual skills
    db.query(ExtractedSkill).filter(
        ExtractedSkill.candidate_id == candidate.id,
        ExtractedSkill.source == "auto",
    ).delete(synchronize_session=False)

    existing_manual = {
        s.canonical_name.lower()
        for s in db.query(ExtractedSkill)
        .filter(ExtractedSkill.candidate_id == candidate.id)
        .all()
    }
    for sk in skills:
        if sk.canonical_name.lower() in existing_manual:
            continue
        db.add(
            ExtractedSkill(
                candidate_id=candidate.id,
                resume_id=resume.id,
                skill_name=sk.matched_term,
                canonical_name=sk.canonical_name,
                category=sk.category,
                source="auto",
                is_verified=False,
                confidence=sk.confidence,
            )
        )

    # Refresh Education, WorkExperience, Projects, Certifications for this candidate
    db.query(Education).filter(Education.candidate_id == candidate.id).delete(synchronize_session=False)
    for edu in parsed.get("education", []):
        db.add(Education(candidate_id=candidate.id, resume_id=resume.id, **edu))

    db.query(WorkExperience).filter(WorkExperience.candidate_id == candidate.id).delete(synchronize_session=False)
    for exp in parsed.get("work_experience", []):
        db.add(WorkExperience(candidate_id=candidate.id, resume_id=resume.id, **exp))

    db.query(Project).filter(Project.candidate_id == candidate.id).delete(synchronize_session=False)
    for proj in parsed.get("projects", []):
        db.add(
            Project(
                candidate_id=candidate.id,
                resume_id=resume.id,
                title=proj["title"],
                description=proj.get("description"),
                technologies_json=proj.get("technologies", []),
                url=proj.get("url"),
            )
        )

    db.query(Certification).filter(Certification.candidate_id == candidate.id).delete(synchronize_session=False)
    for cert in parsed.get("certifications", []):
        db.add(Certification(candidate_id=candidate.id, resume_id=resume.id, **cert))

    db.commit()
    db.refresh(resume)
    db.refresh(candidate)
    return resume


def ingest_resume_upload(
    db: Session,
    filename: str,
    content: bytes,
    uploaded_by_user_id: int,
    role: str,
    candidate_id: Optional[int] = None,
) -> tuple[Resume, CandidateProfile]:
    """Validate, store, extract, parse, and persist an uploaded resume."""
    extracted: ExtractedDocument = process_upload_and_extract(filename, content)

    candidate: Optional[CandidateProfile] = None
    if role == "job_seeker":
        candidate = (
            db.query(CandidateProfile)
            .filter(CandidateProfile.user_id == uploaded_by_user_id)
            .first()
        )
        if not candidate:
            candidate = CandidateProfile(user_id=uploaded_by_user_id, full_name="Unknown")
            db.add(candidate)
            db.flush()
    else:
        if candidate_id:
            candidate = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
        if not candidate:
            candidate = CandidateProfile(
                owner_recruiter_id=uploaded_by_user_id,
                full_name="Unknown",
                hiring_stage="new",
            )
            db.add(candidate)
            db.flush()

    # Mark older resumes as non-primary
    db.query(Resume).filter(Resume.candidate_id == candidate.id).update({"is_primary": False})

    resume = Resume(
        candidate_id=candidate.id,
        uploaded_by_user_id=uploaded_by_user_id,
        original_filename=extracted.original_filename,
        stored_filename=extracted.stored_filename,
        file_path=extracted.file_path,
        file_type=extracted.file_type,
        file_size_bytes=extracted.file_size_bytes,
        file_hash=extracted.file_hash,
        extraction_method=extracted.extraction_method,
        parse_status="pending",
        is_primary=True,
    )
    db.add(resume)
    db.flush()

    _apply_parsed_resume(db, resume, candidate, extracted.text, extracted.extraction_method)
    logger.info("Parsed resume id=%s for candidate id=%s", resume.id, candidate.id)
    return resume, candidate


def reprocess_resume(db: Session, resume: Resume) -> Resume:
    """Re-extract text from the stored file and re-run NLP/skill extraction."""
    raw_text, method = extract_text_from_file(resume.file_path, resume.file_type)
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    if not candidate:
        raise ValueError("Associated candidate profile not found.")
    return _apply_parsed_resume(db, resume, candidate, raw_text, method)
