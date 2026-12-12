from app.db.models import JobSource
from app.services.job_discovery.base import NormalizedJob
from app.services.job_discovery.service import upsert_normalized_jobs
from tests.conftest import make_sample_pdf_bytes


def _login(client, email: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_recruiter_matching_exports_and_skill_dictionary(client):
    token = _login(client, "recruiter@careermatch.dev", "Recruiter123!")
    headers = {"Authorization": f"Bearer {token}"}

    # Add a custom skill dynamically without code changes
    sk = client.post(
        "/api/skills",
        headers=headers,
        json={
            "canonical_name": "Polars",
            "category": "Data Science",
            "synonyms": ["polars df"],
        },
    )
    assert sk.status_code in {201, 400}

    # Upload candidate resume
    pdf = make_sample_pdf_bytes(
        [
            "Lucas Vance",
            "lucas.vance@example.com | (206) 555-8899",
            "Professional Summary",
            "4 years of experience in Python, FastAPI, PostgreSQL, NLP, and Docker.",
            "Technical Skills",
            "Python, FastAPI, PostgreSQL, NLP, Scikit-learn, Docker, Polars df",
            "Work Experience",
            "Backend Engineer - DataMesh",
            "Jan 2021 - Present",
            "Education",
            "Bachelor of Science in Computer Science, University of Washington, 2020",
        ]
    )
    up = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("lucas.pdf", pdf, "application/pdf")},
    )
    assert up.status_code == 201
    cand_id = up.json()["candidate_id"]

    # Create job description
    jd = client.post(
        "/api/jobs",
        headers=headers,
        json={
            "title": "Senior Python NLP Developer",
            "company_name": "CareerMatch Labs",
            "description": "Build FastAPI and PostgreSQL NLP systems.",
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "NLP"],
            "preferred_skills": ["Docker", "Polars"],
            "min_experience_years": 3,
            "education_requirement": "Bachelor's in Computer Science",
            "work_mode": "remote",
        },
    )
    assert jd.status_code == 201
    jd_id = jd.json()["id"]

    # Rank candidates for JD
    ranked = client.get(f"/api/matching/candidates/{jd_id}", headers=headers)
    assert ranked.status_code == 200
    rows = ranked.json()
    assert len(rows) >= 1
    top = next(r for r in rows if r["candidate_id"] == cand_id)
    assert top["overall_score"] >= 70.0
    assert "Python" in top["matched_skills"]
    assert "do not represent hiring probability" in top["notice"].lower()

    # Exports: CSV, Excel, PDF
    csv_r = client.get("/api/candidates/export/csv", headers=headers)
    assert csv_r.status_code == 200 and b"Lucas Vance" in csv_r.content

    xlsx_r = client.get("/api/candidates/export/xlsx", headers=headers)
    assert xlsx_r.status_code == 200 and xlsx_r.content[:2] == b"PK"

    pdf_r = client.get(f"/api/candidates/{cand_id}/report/pdf", headers=headers)
    assert pdf_r.status_code == 200 and pdf_r.content[:4] == b"%PDF"


def test_duplicate_job_detection(db_session):
    src = db_session.query(JobSource).filter(JobSource.provider_type == "demo").first()
    assert src is not None

    dup_items = [
        NormalizedJob(
            external_id="dup-1",
            title="Unique Cloud Architect",
            company="Nimbus Tech",
            description="AWS and Kubernetes architecture",
            required_skills=["AWS", "Kubernetes"],
            location="Seattle, WA",
            application_url="https://example.com/1",
        ),
        NormalizedJob(
            external_id="dup-2",
            title="unique cloud architect ",
            company="  Nimbus Tech",
            description="Duplicate normalized job",
            required_skills=["AWS"],
            location="seattle, wa",
            application_url="https://example.com/2",
        ),
    ]
    proc, created = upsert_normalized_jobs(db_session, src, dup_items)
    db_session.commit()
    assert proc == 2
    assert created == 1


def test_seeker_recommendations_applications_and_notifications(client):
    token = _login(client, "seeker@careermatch.dev", "Seeker123!")
    headers = {"Authorization": f"Bearer {token}"}

    # Upload resume so seeker has Python/FastAPI/React skills
    pdf = make_sample_pdf_bytes(
        [
            "Priya Nair",
            "priya@example.com | (408) 555-4411",
            "Technical Skills",
            "Python, FastAPI, PostgreSQL, React, TypeScript, NLP, Scikit-learn",
            "Work Experience",
            "Software Engineer - WebScale",
            "Jan 2021 - Present",
            "Education",
            "Bachelor of Science in Computer Science, Stanford University, 2020",
        ]
    )
    up = client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("priya.pdf", pdf, "application/pdf")},
    )
    assert up.status_code == 201

    recs = client.get("/api/jobs/recommended", headers=headers)
    assert recs.status_code == 200
    rec_list = recs.json()
    assert len(rec_list) >= 1
    first_job_id = rec_list[0]["job"]["id"]
    assert rec_list[0]["category"] in {"Excellent Match", "Good Match", "Potential Match"}

    # Save job + submit feedback
    assert client.post(f"/api/jobs/{first_job_id}/save", headers=headers, json={"notes": "Great fit"}).status_code == 200
    assert (
        client.post(
            f"/api/jobs/{first_job_id}/feedback",
            headers=headers,
            json={"feedback_type": "relevant"},
        ).status_code
        == 200
    )

    # Track application & update stage
    app_res = client.post(
        "/api/applications",
        headers=headers,
        json={"job_listing_id": first_job_id, "status": "Applied", "notes": "Submitted via portal"},
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["id"]
    upd = client.patch(
        f"/api/applications/{app_id}",
        headers=headers,
        json={"status": "Interview", "notes": "Phone screen scheduled"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "Interview"
    assert len(upd.json()["timeline_json"]) == 2

    # Notification preferences + trigger alerts via admin + unsubscribe token
    pref = client.patch(
        "/api/notifications/preferences",
        headers=headers,
        json={"alerts_enabled": True, "frequency": "daily", "min_match_score": 40.0},
    )
    assert pref.status_code == 200
    unsub_tok = pref.json()["unsubscribe_token"]

    admin_tok = _login(client, "admin@careermatch.dev", "Admin123!")
    trig = client.post(
        "/api/automation/trigger-alerts?sync=true",
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert trig.status_code == 200

    notifs = client.get("/api/notifications", headers=headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1

    # Unsubscribe via token works without auth
    unsub = client.post(f"/api/notifications/unsubscribe?token={unsub_tok}")
    assert unsub.status_code == 200
    pref_after = client.get("/api/notifications/preferences", headers=headers)
    assert pref_after.json()["alerts_enabled"] is False
