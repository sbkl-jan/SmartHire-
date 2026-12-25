import io

from docx import Document


PASSWORD = "StrongPass123!"


def auth_headers(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Match Person", "email": "match@example.com", "password": PASSWORD},
    )
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


def make_resume():
    document = Document()
    document.add_heading("Match Person", 0)
    document.add_paragraph("Python, Flask, SQLAlchemy, PostgreSQL, Docker")
    document.add_paragraph("Built REST APIs and led a team.")
    document.save(output := io.BytesIO())
    return output.getvalue()


def test_job_extraction_and_match(client):
    headers = auth_headers(client)

    resume_response = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(make_resume()), "resume.docx")},
        content_type="multipart/form-data",
    )
    resume_id = resume_response.get_json()["resume"]["id"]

    job_response = client.post(
        "/api/analysis/jobs",
        headers=headers,
        json={
            "title": "Python Backend Engineer",
            "text": (
                "We need Python, Flask, PostgreSQL, Docker, AWS, and communication "
                "experience to build REST APIs."
            ),
        },
    )
    assert job_response.status_code == 201
    job_id = job_response.get_json()["job"]["id"]
    assert "Python" in job_response.get_json()["job"]["extracted"]["skills"]

    match_response = client.post(
        "/api/analysis/compare",
        headers=headers,
        json={"resume_id": resume_id, "job_id": job_id},
    )
    assert match_response.status_code == 201
    result = match_response.get_json()["analysis"]["result"]
    assert "Python" in result["matched_skills"]
    assert "AWS" in result["missing_skills"]
    assert 0 <= result["score"] <= 100
    assert result["formula"]


def test_history_is_owner_scoped(client):
    headers = auth_headers(client)

    upload = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(make_resume()), "resume.docx")},
        content_type="multipart/form-data",
    )
    job = client.post(
        "/api/analysis/jobs",
        headers=headers,
        json={"title": "Backend Role", "text": "Python Flask PostgreSQL REST APIs Docker AWS"},
    )

    client.post(
        "/api/analysis/compare",
        headers=headers,
        json={
            "resume_id": upload.get_json()["resume"]["id"],
            "job_id": job.get_json()["job"]["id"],
        },
    )
    history = client.get("/api/analysis/history", headers=headers)
    assert history.status_code == 200
    assert len(history.get_json()["analyses"]) == 1
