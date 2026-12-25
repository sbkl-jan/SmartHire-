from werkzeug.security import check_password_hash

from backend import db
from backend.models import Analysis, JobDescription, Resume, User


PASSWORD = "StrongPass123!"


def register(client, email="person@example.com"):
    return client.post(
        "/api/auth/register",
        json={"name": "Test Person", "email": email, "password": PASSWORD},
    )


def auth_header(response):
    token = response.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_register_hashes_password_and_returns_profile(client, app):
    response = register(client)

    assert response.status_code == 201
    body = response.get_json()
    assert "access_token" in body
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="person@example.com"))
        assert user is not None
        assert check_password_hash(user.password_hash, PASSWORD)


def test_duplicate_registration_is_rejected(client):
    assert register(client).status_code == 201
    response = register(client)
    assert response.status_code == 409


def test_login_logout_and_protected_profile(client):
    registered = register(client)
    headers = auth_header(registered)

    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200

    blocked = client.get("/api/auth/me", headers=headers)
    assert blocked.status_code == 401


def test_login_and_profile_update(client):
    register(client)
    login = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200
    headers = auth_header(login)

    response = client.patch(
        "/api/auth/me",
        headers=headers,
        json={"name": "Updated Person", "email": "updated@example.com"},
    )
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "updated@example.com"


def test_password_change_and_old_password_rejection(client):
    registered = register(client)
    headers = auth_header(registered)

    response = client.put(
        "/api/auth/password",
        headers=headers,
        json={
            "current_password": PASSWORD,
            "new_password": "AnotherStrong456!",
        },
    )
    assert response.status_code == 200

    login = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": PASSWORD},
    )
    assert login.status_code == 401


def test_account_deletion(client):
    registered = register(client)
    headers = auth_header(registered)

    response = client.delete("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_security_headers(client):
    response = client.get("/api/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_development_cors_origin(client):
    response = client.get(
        "/api/health",
        headers={"Origin": "http://127.0.0.1:5174"},
    )
    assert response.headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:5174"


def test_account_deletion_removes_linked_data(client, app):
    registered = register(client, "linked@example.com")
    headers = auth_header(registered)

    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="linked@example.com"))
        resume = Resume(
            user_id=user.id,
            original_name="resume.pdf",
            mime_type="application/pdf",
            byte_size=100,
            extracted_text="Python",
            structured_data={"skills": ["Python"]},
        )
        job = JobDescription(
            user_id=user.id,
            title="Python Developer",
            text="Python experience required",
            extracted_data={"skills": ["Python"]},
        )
        db.session.add_all([resume, job])
        db.session.flush()
        analysis = Analysis(
            user_id=user.id,
            resume_id=resume.id,
            job_id=job.id,
            score=75,
            result={"score": 75},
        )
        db.session.add(analysis)
        db.session.commit()

    response = client.delete("/api/auth/me", headers=headers)
    assert response.status_code == 200

    with app.app_context():
        assert db.session.scalar(db.select(db.func.count()).select_from(Resume)) == 0
        assert db.session.scalar(db.select(db.func.count()).select_from(JobDescription)) == 0
        assert db.session.scalar(db.select(db.func.count()).select_from(Analysis)) == 0
