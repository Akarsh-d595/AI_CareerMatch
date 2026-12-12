from tests.conftest import make_sample_pdf_bytes


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_login_me_logout_and_password_reset(client):
    # Register new job seeker
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "test.seeker1@example.com",
            "password": "StrongPassword123!",
            "full_name": "Elena Rostova",
            "role": "job_seeker",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "job_seeker"

    # /me succeeds
    me = client.get("/api/auth/me", headers=_auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == "test.seeker1@example.com"

    # Logout revokes token
    out = client.post("/api/auth/logout", headers=_auth_header(token))
    assert out.status_code == 200
    me_after = client.get("/api/auth/me", headers=_auth_header(token))
    assert me_after.status_code == 401

    # Login works
    login = client.post(
        "/api/auth/login",
        json={"email": "test.seeker1@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200

    # Forgot & reset password
    forgot = client.post("/api/auth/forgot-password", json={"email": "test.seeker1@example.com"})
    assert forgot.status_code == 200
    reset_tok = forgot.json().get("reset_token_preview")
    assert reset_tok

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": reset_tok, "new_password": "NewStrongPassword456!"},
    )
    assert reset.status_code == 200

    relogin = client.post(
        "/api/auth/login",
        json={"email": "test.seeker1@example.com", "password": "NewStrongPassword456!"},
    )
    assert relogin.status_code == 200


def test_recruiter_and_seeker_private_data_isolation(client):
    # Register Recruiter A and Recruiter B
    rec_a = client.post(
        "/api/auth/register",
        json={
            "email": "recruiter.a@example.com",
            "password": "Password123!",
            "full_name": "Recruiter A",
            "role": "recruiter",
            "company_name": "Alpha Co",
        },
    ).json()
    rec_b = client.post(
        "/api/auth/register",
        json={
            "email": "recruiter.b@example.com",
            "password": "Password123!",
            "full_name": "Recruiter B",
            "role": "recruiter",
            "company_name": "Beta Co",
        },
    ).json()

    pdf_bytes = make_sample_pdf_bytes(
        [
            "Private Candidate",
            "private.cand@example.com | +1 555-222-3333",
            "Technical Skills",
            "Python, FastAPI, PostgreSQL",
        ]
    )
    up = client.post(
        "/api/resumes/upload",
        headers=_auth_header(rec_a["access_token"]),
        files={"file": ("private_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201, up.text
    resume_id = up.json()["id"]
    cand_id = up.json()["candidate_id"]

    # Recruiter B must NOT access Recruiter A's candidate or resume
    assert (
        client.get(f"/api/candidates/{cand_id}", headers=_auth_header(rec_b["access_token"])).status_code
        == 403
    )
    assert (
        client.get(f"/api/resumes/{resume_id}", headers=_auth_header(rec_b["access_token"])).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/resumes/{resume_id}/download",
            headers=_auth_header(rec_b["access_token"]),
        ).status_code
        == 403
    )

    # Job seeker cannot access recruiter endpoints or Recruiter A's private resume
    seeker = client.post(
        "/api/auth/register",
        json={
            "email": "isolated.seeker@example.com",
            "password": "Password123!",
            "full_name": "Isolated Seeker",
            "role": "job_seeker",
        },
    ).json()
    assert (
        client.get(f"/api/resumes/{resume_id}", headers=_auth_header(seeker["access_token"])).status_code
        == 403
    )
    assert (
        client.get("/api/candidates/dashboard/stats", headers=_auth_header(seeker["access_token"])).status_code
        == 403
    )
