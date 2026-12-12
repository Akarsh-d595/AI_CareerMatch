from unittest.mock import patch

from tests.conftest import (
    make_blank_pdf_bytes,
    make_sample_docx_bytes,
    make_sample_pdf_bytes,
    make_sample_png_bytes,
)


SAMPLE_RESUME_LINES = [
    "Maya Lin",
    "San Francisco, CA | maya.lin@example.com | (415) 555-0198",
    "https://linkedin.com/in/mayalin-eng | https://github.com/mayalin-dev | https://mayalin.dev",
    "Professional Summary",
    "Backend engineer with 4 years of experience building Python and NLP services.",
    "Technical Skills",
    "Python, JS, ReactJS, FastAPI, Postgres, Docker, ML, NLP, Scikit-learn, Git",
    "Soft Skills",
    "Leadership, Communication, Problem Solving",
    "Work Experience",
    "Senior Software Engineer - Horizon AI",
    "Jan 2022 - Present",
    "- Built FastAPI microservices and PostgreSQL pipelines.",
    "Software Engineer - CloudPulse",
    "Jun 2020 - Dec 2021",
    "- Developed ReactJS dashboards and REST APIs.",
    "Education",
    "Bachelor of Science in Computer Science",
    "University of California, Berkeley, 2016 - 2020",
    "Projects",
    "DocSense OCR: Document parser built with PyMuPDF and Tesseract",
    "Certifications",
    "AWS Certified Developer - Amazon Web Services, 2023",
    "Achievements",
    "- Won 1st place at FinTech AI Hackathon 2023",
]


def _login_seeker(client) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "seeker@careermatch.dev", "password": "Seeker123!"},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_pdf_upload_extraction_regex_nlp_and_skills(client):
    token = _login_seeker(client)
    pdf_bytes = make_sample_pdf_bytes(SAMPLE_RESUME_LINES)

    up = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("maya_lin_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201, up.text
    data = up.json()
    assert data["extraction_method"] == "pymupdf"
    assert data["parse_status"] == "completed"

    # Regex checks
    rx = data["regex_entities_json"]
    assert "maya.lin@example.com" in rx["emails"]
    assert "(415) 555-0198" in rx["phones"]
    assert "linkedin.com/in/mayalin-eng" in rx["linkedin_url"]
    assert "github.com/mayalin-dev" in rx["github_url"]
    assert rx["years_of_experience"] is not None and rx["years_of_experience"] >= 4.0

    # Section detection checks
    secs = data["sections_json"]
    assert "summary" in secs
    assert "technical_skills" in secs
    assert "work_experience" in secs
    assert "education" in secs
    assert "projects" in secs
    assert "certifications" in secs
    assert "achievements" in secs

    # Profile + synonym skill normalization checks (JS->JavaScript, ReactJS->React, Postgres->PostgreSQL, ML->Machine Learning)
    prof = client.get("/api/candidates/me/profile", headers={"Authorization": f"Bearer {token}"})
    assert prof.status_code == 200
    pdata = prof.json()
    canon_skills = {s["canonical_name"] for s in pdata["skills"]}
    assert {"Python", "JavaScript", "React", "FastAPI", "PostgreSQL", "Machine Learning", "Natural Language Processing"}.issubset(
        canon_skills
    )
    assert len(pdata["education"]) >= 1
    assert len(pdata["work_experience"]) >= 2

    # User skill correction works
    corr = client.put(
        f"/api/resumes/{data['id']}/skills",
        headers={"Authorization": f"Bearer {token}"},
        json={"skills": ["Python", "FastAPI", "Kubernetes"]},
    )
    assert corr.status_code == 200
    assert {s["canonical_name"] for s in corr.json()} == {"Python", "FastAPI", "Kubernetes"}


def test_docx_extraction(client):
    token = _login_seeker(client)
    docx_bytes = make_sample_docx_bytes(SAMPLE_RESUME_LINES)
    up = client.post(
        "/api/resumes/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "maya_lin_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up.status_code == 201, up.text
    assert up.json()["extraction_method"] == "python-docx"
    assert "Maya Lin" in up.json()["raw_text"]


def test_ocr_extraction_for_image_and_scanned_pdf(client):
    token = _login_seeker(client)
    ocr_mock_text = "\n".join(SAMPLE_RESUME_LINES)

    with patch("app.services.document_extractor.pytesseract.image_to_string", return_value=ocr_mock_text):
        png_bytes = make_sample_png_bytes("Maya Lin Resume")
        up_img = client.post(
            "/api/resumes/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("scan.png", png_bytes, "image/png")},
        )
        assert up_img.status_code == 201, up_img.text
        assert up_img.json()["extraction_method"] == "tesseract_ocr"

        blank_pdf = make_blank_pdf_bytes()
        up_scanned = client.post(
            "/api/resumes/upload",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("scanned.pdf", blank_pdf, "application/pdf")},
        )
        assert up_scanned.status_code == 201, up_scanned.text
        assert up_scanned.json()["extraction_method"] == "tesseract_ocr"


def test_invalid_empty_and_corrupted_files(client):
    token = _login_seeker(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Unsupported extension
    r1 = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert r1.status_code == 400

    # Empty 0-byte PDF
    r2 = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert r2.status_code == 400

    # Corrupted PDF bytes
    r3 = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("corrupt.pdf", b"NOT_A_PDF_FILE", "application/pdf")},
    )
    assert r3.status_code == 400

    # Corrupted DOCX bytes
    r4 = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("corrupt.docx", b"not-a-zip", "application/octet-stream")},
    )
    assert r4.status_code == 400
