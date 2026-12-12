from functools import lru_cache
import re
from typing import Optional

from nltk.stem import PorterStemmer

try:
    import spacy
except (ImportError, OSError):
    spacy = None

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.regex_extractor import DATE_RANGE_RE, EMAIL_RE, PHONE_RE, _parse_month_year

logger = get_logger("nlp_pipeline")

BASIC_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "that", "the", "to", "was", "were",
    "will", "with", "i", "we", "you", "they", "this", "or", "but", "not", "my",
    "our", "their", "have", "had", "can", "could", "would", "should", "using",
}

SECTION_PATTERNS: dict[str, list[str]] = {
    "summary": [
        r"professional\s+summary", r"executive\s+summary", r"career\s+summary",
        r"summary", r"profile", r"about\s+me", r"objective", r"career\s+objective",
    ],
    "technical_skills": [
        r"technical\s+skills", r"core\s+competencies", r"skills\s*&\s*technologies",
        r"technologies", r"tech\s+stack", r"skills", r"programming\s+skills",
    ],
    "soft_skills": [
        r"soft\s+skills", r"interpersonal\s+skills", r"leadership\s+skills",
        r"personal\s+skills",
    ],
    "work_experience": [
        r"work\s+experience", r"professional\s+experience", r"employment\s+history",
        r"experience", r"career\s+history", r"work\s+history",
    ],
    "education": [
        r"education", r"academic\s+background", r"academic\s+qualifications",
        r"qualifications",
    ],
    "projects": [
        r"projects", r"key\s+projects", r"personal\s+projects", r"selected\s+projects",
    ],
    "certifications": [
        r"certifications?", r"licenses?\s*(?:&|and)?\s*certifications?",
        r"credentials", r"courses?\s*(?:&|and)?\s*certifications?",
    ],
    "achievements": [
        r"achievements?", r"awards?\s*(?:&|and)?\s*honors?", r"honors?",
        r"accomplishments?", r"publications?",
    ],
}

DEGREE_RE = re.compile(
    r"\b(Ph\.?D\.?|Doctorate|Master(?:'s)?|M\.?S\.?|M\.?Sc\.?|M\.?Tech|M\.?B\.?A\.?|"
    r"Bachelor(?:'s)?|B\.?S\.?|B\.?Sc\.?|B\.?Tech|B\.?E\.?|B\.?A\.?|Associate(?:'s)?|Diploma)\b",
    re.IGNORECASE,
)
GPA_RE = re.compile(r"\b(?:GPA|CGPA)\s*:?\s*(\d(?:\.\d{1,2})?(?:\s*/\s*(?:4\.0|10\.0|4|10))?)", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")

JOB_TITLE_HINT_RE = re.compile(
    r"\b(Engineer|Developer|Scientist|Analyst|Architect|Manager|Lead|Director|"
    r"Consultant|Specialist|Intern|Administrator|Designer|Researcher|Officer|Coordinator)\b",
    re.IGNORECASE,
)

INSTITUTION_HINT_RE = re.compile(
    r"\b(University|Institute|College|School|Academy|Polytechnic)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def get_spacy_nlp():
    """Load spaCy model once and cache it; fallback gracefully if spaCy/torch runtime is unavailable."""
    if spacy is None:
        logger.warning("spaCy unavailable in current runtime; using lightweight NLTK + regex fallback.")
        return None
    settings = get_settings()
    try:
        nlp = spacy.load(settings.SPACY_MODEL_NAME)
        logger.info("Loaded spaCy model: %s", settings.SPACY_MODEL_NAME)
    except Exception:
        nlp = spacy.blank("en")
        logger.info("Using lightweight spaCy blank('en') pipeline with EntityRuler")

    if "entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler", before="ner" if "ner" in nlp.pipe_names else None)
        patterns = [
            {"label": "DEGREE", "pattern": [{"LOWER": {"IN": ["b.s.", "bs", "b.tech", "btech", "b.e.", "m.s.", "ms", "m.tech", "mba", "phd", "ph.d."]}}]},
            {"label": "ROLE", "pattern": [{"LOWER": {"IN": ["senior", "staff", "lead", "junior", "principal"]}}, {"LOWER": {"IN": ["software", "data", "ml", "ai", "backend", "frontend", "full-stack", "devops", "security"]}}, {"LOWER": {"IN": ["engineer", "developer", "scientist", "analyst", "architect"]}}]},
        ]
        ruler.add_patterns(patterns)
    return nlp


_stemmer = PorterStemmer()


def detect_sections(text: str) -> dict[str, str]:
    """Identify standard resume sections using heading matching."""
    lines = text.splitlines()
    sections: dict[str, list[str]] = {k: [] for k in SECTION_PATTERNS}
    current_section: Optional[str] = None
    header_lines: list[str] = []

    compiled_headers: list[tuple[str, re.Pattern]] = []
    for sec_name, pats in SECTION_PATTERNS.items():
        joined = "|".join(pats)
        compiled_headers.append(
            (sec_name, re.compile(rf"^\s*(?:[#*\-•]+\s*)?(?:{joined})\s*:?\s*$", re.IGNORECASE))
        )

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_section:
                sections[current_section].append("")
            continue

        matched_section: Optional[str] = None
        if len(stripped) <= 60:
            for sec_name, pat in compiled_headers:
                if pat.match(stripped):
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            continue

        if current_section is None:
            header_lines.append(stripped)
        else:
            sections[current_section].append(stripped)

    result = {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}
    if header_lines:
        result["_header"] = "\n".join(header_lines).strip()
    return result


def extract_nlp_features(text: str) -> dict:
    """Run tokenization, stop-word removal, lemmatization/stemming, n-grams, and NER."""
    nlp = get_spacy_nlp()
    tokens: list[str] = []
    lemmas: list[str] = []
    stems: list[str] = []
    entities: dict[str, list[str]] = {"PERSON": [], "ORG": [], "GPE": [], "DEGREE": [], "ROLE": []}

    if nlp is not None:
        doc = nlp(text[:100_000])  # Bound input length for low-resource safety
        for tok in doc:
            if tok.is_space or tok.is_punct or tok.like_num:
                continue
            low = tok.text.lower().strip()
            if len(low) < 2 or low in BASIC_STOPWORDS or tok.is_stop:
                continue
            tokens.append(low)
            lemma = tok.lemma_.lower().strip() if tok.lemma_ else low
            lemmas.append(lemma)
            stems.append(_stemmer.stem(low))

        for ent in doc.ents:
            if ent.label_ in entities:
                val = ent.text.strip()
                if val and val not in entities[ent.label_]:
                    entities[ent.label_].append(val)
    else:
        for raw_tok in re.findall(r"[A-Za-z][A-Za-z0-9.+#/-]{1,}", text[:100_000]):
            low = raw_tok.lower().strip(".,;:")
            if len(low) < 2 or low in BASIC_STOPWORDS:
                continue
            tokens.append(low)
            lemmas.append(low)
            stems.append(_stemmer.stem(low))
        for deg in DEGREE_RE.findall(text):
            if deg not in entities["DEGREE"]:
                entities["DEGREE"].append(deg)

    bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
    trigrams = [f"{tokens[i]} {tokens[i + 1]} {tokens[i + 2]}" for i in range(len(tokens) - 2)]
    top_ngrams = list(dict.fromkeys(bigrams[:150] + trigrams[:100]))[:60]

    return {
        "token_count": len(tokens),
        "sample_lemmas": list(dict.fromkeys(lemmas))[:40],
        "sample_stems": list(dict.fromkeys(stems))[:40],
        "top_ngrams": top_ngrams,
        "entities": entities,
    }


def _guess_candidate_name(header_text: str, nlp_entities: dict) -> str:
    """Extract candidate name conservatively from top header lines or NER; never invent."""
    if header_text:
        for line in header_text.splitlines()[:5]:
            clean = line.strip()
            if not clean:
                continue
            if EMAIL_RE.search(clean) or PHONE_RE.search(clean) or "http" in clean.lower() or "linkedin" in clean.lower():
                continue
            words = clean.split()
            if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z.'-]*$", w) for w in words):
                # Avoid common non-name headings
                if clean.lower() not in {"resume", "curriculum vitae", "cv", "profile"}:
                    return clean

    persons = nlp_entities.get("entities", {}).get("PERSON", [])
    if persons:
        return persons[0]
    return "Unknown"


def _guess_location(header_text: str, nlp_entities: dict) -> Optional[str]:
    if header_text:
        loc_match = re.search(
            r"\b([A-Z][a-zA-Z\s]{1,25},\s*(?:[A-Z]{2}|[A-Z][a-zA-Z\s]{2,20}))\b",
            header_text,
        )
        if loc_match:
            return loc_match.group(1).strip()
    gpes = nlp_entities.get("entities", {}).get("GPE", [])
    return gpes[0] if gpes else None


def _parse_education(edu_text: str) -> list[dict]:
    if not edu_text:
        return []
    entries: list[dict] = []
    blocks = [b.strip() for b in re.split(r"\n{2,}", edu_text) if b.strip()]
    if len(blocks) == 1 and len(edu_text.splitlines()) > 1:
        # Group lines where a degree or institution starts a new item
        blocks = []
        buf: list[str] = []
        for line in edu_text.splitlines():
            s = line.strip()
            if not s:
                continue
            if buf and (DEGREE_RE.search(s) or INSTITUTION_HINT_RE.search(s)) and len(buf) >= 2:
                blocks.append("\n".join(buf))
                buf = [s]
            else:
                buf.append(s)
        if buf:
            blocks.append("\n".join(buf))

    for block in blocks:
        lines = [l.strip(" -•\t") for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        degree_m = DEGREE_RE.search(block)
        gpa_m = GPA_RE.search(block)
        years = YEAR_RE.findall(block)
        institution = "Unknown"
        for line in lines:
            if INSTITUTION_HINT_RE.search(line):
                institution = re.split(r"\||,", line)[0].strip()
                break
        if institution == "Unknown" and lines:
            institution = lines[0][:255]

        field_of_study = None
        if degree_m:
            after = block[degree_m.end():].splitlines()[0]
            field_match = re.search(r"(?:in|of)\s+([A-Za-z0-9 &/-]{2,60})", after, re.IGNORECASE)
            if field_match:
                field_of_study = field_match.group(1).strip(" ,.-|")

        entries.append(
            {
                "institution": institution[:255],
                "degree": degree_m.group(0) if degree_m else None,
                "field_of_study": field_of_study,
                "start_year": years[0] if len(years) >= 2 else None,
                "end_year": years[-1] if years else None,
                "gpa": gpa_m.group(1) if gpa_m else None,
                "is_current": "present" in block.lower() or "expected" in block.lower(),
            }
        )
    return entries


def _parse_work_experience(exp_text: str) -> list[dict]:
    if not exp_text:
        return []
    entries: list[dict] = []
    lines = [l.rstrip() for l in exp_text.splitlines()]

    # Split into role blocks whenever a line contains a date range or looks like a role header
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        s = line.strip()
        if not s:
            if current:
                blocks.append(current)
                current = []
            continue
        if current and DATE_RANGE_RE.search(s) and not s.startswith(("-", "•", "*")):
            # If the previous line was the title without dates, keep them together
            if len(current) == 1 and not DATE_RANGE_RE.search(current[0]):
                current.append(s)
            else:
                blocks.append(current)
                current = [s]
        else:
            current.append(s)
    if current:
        blocks.append(current)

    for blk in blocks:
        blk_text = "\n".join(blk)
        date_m = DATE_RANGE_RE.search(blk_text)
        start_date = date_m.group("start").strip() if date_m else None
        end_date = date_m.group("end").strip() if date_m else None
        is_current = bool(end_date and end_date.lower() in {"present", "current", "now"})

        duration_months: Optional[int] = None
        if start_date and end_date:
            s_my = _parse_month_year(start_date)
            e_my = _parse_month_year(end_date)
            if s_my and e_my:
                duration_months = max(1, (e_my[0] * 12 + e_my[1]) - (s_my[0] * 12 + s_my[1]) + 1)

        header_line = re.sub(DATE_RANGE_RE, "", blk[0]).strip(" |-–—,")
        job_title = "Unknown"
        company_name = "Unknown"

        if " at " in header_line.lower():
            parts = re.split(r"\s+at\s+", header_line, maxsplit=1, flags=re.IGNORECASE)
            job_title = parts[0].strip() or "Unknown"
            company_name = parts[1].strip() or "Unknown"
        elif "|" in header_line:
            parts = [p.strip() for p in header_line.split("|") if p.strip()]
            if parts:
                job_title = parts[0]
            if len(parts) > 1:
                company_name = parts[1]
        elif " - " in header_line or " — " in header_line or " – " in header_line:
            parts = [p.strip() for p in re.split(r"\s+[-–—]\s+", header_line, maxsplit=1)]
            if parts:
                job_title = parts[0]
            if len(parts) > 1:
                company_name = parts[1]
        elif header_line:
            if JOB_TITLE_HINT_RE.search(header_line):
                job_title = header_line
            else:
                company_name = header_line

        if company_name == "Unknown" and len(blk) > 1:
            second = re.sub(DATE_RANGE_RE, "", blk[1]).strip(" |-–—,")
            if second and not second.startswith(("-", "•", "*")):
                if job_title == "Unknown" and JOB_TITLE_HINT_RE.search(second):
                    job_title = second
                else:
                    company_name = second

        desc_lines = [
            l.lstrip("-•* ").strip()
            for l in blk[1:]
            if l.strip() and l.strip() != company_name
        ]
        entries.append(
            {
                "job_title": job_title[:255],
                "company_name": company_name[:255],
                "location": None,
                "start_date": start_date,
                "end_date": end_date,
                "is_current": is_current,
                "duration_months": duration_months,
                "description": "\n".join(desc_lines).strip() or None,
            }
        )
    return entries


def _parse_projects(proj_text: str) -> list[dict]:
    if not proj_text:
        return []
    projects: list[dict] = []
    blocks = [b.strip() for b in re.split(r"\n{2,}", proj_text) if b.strip()]
    if len(blocks) == 1:
        blocks = [l.strip(" -•\t") for l in proj_text.splitlines() if l.strip()]

    for blk in blocks[:12]:
        lines = [l.strip(" -•\t") for l in blk.splitlines() if l.strip()]
        if not lines:
            continue
        title = lines[0].split(":")[0].strip()[:255]
        desc = "\n".join(lines[1:]).strip() if len(lines) > 1 else (
            lines[0].split(":", 1)[1].strip() if ":" in lines[0] else None
        )
        url_m = re.search(r"https?://\S+", blk)
        projects.append(
            {
                "title": title,
                "description": desc,
                "technologies": [],
                "url": url_m.group(0).rstrip(".,)") if url_m else None,
            }
        )
    return projects


def _parse_certifications(cert_text: str) -> list[dict]:
    if not cert_text:
        return []
    certs: list[dict] = []
    for line in cert_text.splitlines():
        clean = line.strip(" -•\t")
        if not clean:
            continue
        year_m = YEAR_RE.search(clean)
        parts = [p.strip() for p in re.split(r"\s*[-–|]\s*", clean, maxsplit=1)]
        certs.append(
            {
                "name": parts[0][:255],
                "issuer": parts[1][:255] if len(parts) > 1 and not YEAR_RE.fullmatch(parts[1]) else None,
                "issue_date": year_m.group(1) if year_m else None,
                "expiry_date": None,
                "credential_url": None,
            }
        )
    return certs


def _parse_achievements(ach_text: str) -> list[str]:
    if not ach_text:
        return []
    return [line.strip(" -•*\t") for line in ach_text.splitlines() if line.strip(" -•*\t")]


def parse_resume_structure(text: str, regex_entities: dict) -> dict:
    """Run full NLP + section parsing without inventing missing information."""
    sections = detect_sections(text)
    nlp_features = extract_nlp_features(text)
    header_text = sections.get("_header", "")

    full_name = _guess_candidate_name(header_text, nlp_features)
    location = _guess_location(header_text, nlp_features)
    education = _parse_education(sections.get("education", ""))
    work_experience = _parse_work_experience(sections.get("work_experience", ""))
    projects = _parse_projects(sections.get("projects", ""))
    certifications = _parse_certifications(sections.get("certifications", ""))
    achievements = _parse_achievements(sections.get("achievements", ""))

    summary = sections.get("summary") or None
    headline = None
    if work_experience and work_experience[0]["job_title"] != "Unknown":
        headline = work_experience[0]["job_title"]

    uncertain_fields: list[str] = []
    if full_name == "Unknown":
        uncertain_fields.append("full_name")
    if not regex_entities.get("emails"):
        uncertain_fields.append("email")
    if not regex_entities.get("phones"):
        uncertain_fields.append("phone")
    if regex_entities.get("years_of_experience") is None:
        uncertain_fields.append("total_experience_years")
    if not education:
        uncertain_fields.append("education")
    if not work_experience:
        uncertain_fields.append("work_experience")

    return {
        "sections": {k: v for k, v in sections.items() if k != "_header"},
        "nlp_features": nlp_features,
        "full_name": full_name,
        "location": location,
        "headline": headline,
        "summary": summary,
        "education": education,
        "work_experience": work_experience,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "uncertain_fields": uncertain_fields,
    }
