import io

import fitz
from docx import Document

from backend import db
from backend.models import Resume


PASSWORD = "StrongPass123!"


def register_and_login(client):
    registration = client.post(
        "/api/auth/register",
        json={"name": "Resume Person", "email": "resume@example.com", "password": PASSWORD},
    )
    token = registration.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def make_docx():
    document = Document()
    document.add_heading("Resume Person", 0)
    document.add_paragraph("resume.person@example.com")
    document.add_paragraph("Skills: Python, Flask, SQLAlchemy, PostgreSQL, Docker")
    document.add_paragraph("Education: Bachelor of Computer Science")
    document.save(output := io.BytesIO())
    return output.getvalue()


def make_pdf():
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Resume Person\nPython, React, PostgreSQL\nEducation: Computer Science")
    output = io.BytesIO()
    document.save(output)
    document.close()
    return output.getvalue()


def test_upload_docx_extracts_skills(client, app):
    headers = register_and_login(client)
    response = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(make_docx()), "resume.docx")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    structured = response.get_json()["resume"]["structured"]
    assert "Python" in structured["skills"]
    assert "Flask" in structured["skills"]
    assert structured["email"] == "resume.person@example.com"

    with app.app_context():
        resume = db.session.scalar(db.select(Resume))
        assert "Python" in resume.extracted_text


def test_upload_pdf_extracts_text(client):
    headers = register_and_login(client)
    response = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(make_pdf()), "resume.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    assert "Python" in response.get_json()["resume"]["structured"]["skills"]


def test_rejects_wrong_extension_and_missing_auth(client):
    response = client.post(
        "/api/resumes/upload",
        data={"file": (io.BytesIO(b"hello"), "resume.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 401

    headers = register_and_login(client)
    response = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"hello"), "resume.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400


def test_resume_list_and_delete(client):
    headers = register_and_login(client)
    client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(make_docx()), "resume.docx")},
        content_type="multipart/form-data",
    )

    listed = client.get("/api/resumes", headers=headers)
    assert listed.status_code == 200
    assert len(listed.get_json()["resumes"]) == 1

    resume_id = listed.get_json()["resumes"][0]["id"]
    deleted = client.delete(f"/api/resumes/{resume_id}", headers=headers)
    assert deleted.status_code == 200
    assert client.get("/api/resumes", headers=headers).get_json()["resumes"] == []
