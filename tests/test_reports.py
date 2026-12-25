import io

from docx import Document


PASSWORD = "StrongPass123!"


def setup_comparison(client):
    registration = client.post(
        "/api/auth/register",
        json={"name": "Report Person", "email": "report@example.com", "password": PASSWORD},
    )
    headers = {"Authorization": f"Bearer {registration.get_json()['access_token']}"}

    document = Document()
    document.add_paragraph("Python Flask PostgreSQL Docker")
    document.save(output := io.BytesIO())
    resume = client.post(
        "/api/resumes/upload",
        headers=headers,
        data={"file": (io.BytesIO(output.getvalue()), "resume.docx")},
        content_type="multipart/form-data",
    )

    job_ids = []
    for title, text in (
        ("Backend Engineer", "Python Flask PostgreSQL Docker AWS"),
        ("Platform Engineer", "Python Docker Kubernetes AWS Terraform"),
    ):
        job = client.post(
            "/api/analysis/jobs",
            headers=headers,
            json={"title": title, "text": text},
        )
        job_ids.append(job.get_json()["job"]["id"])

    compare = client.post(
        "/api/analysis/compare-multiple",
        headers=headers,
        json={
            "resume_id": resume.get_json()["resume"]["id"],
            "job_ids": job_ids,
        },
    )
    return headers, compare.get_json()["comparisons"]


def test_multiple_comparison_and_exports(client):
    headers, comparisons = setup_comparison(client)
    assert len(comparisons) == 2
    assert comparisons[0]["analysis"]["score"] >= comparisons[1]["analysis"]["score"]

    analysis_id = comparisons[0]["analysis"]["id"]
    csv_report = client.get(
        f"/api/analysis/reports/{analysis_id}.csv",
        headers=headers,
    )
    assert csv_report.status_code == 200
    assert csv_report.mimetype == "text/csv"
    assert b"Matched skills" in csv_report.data

    json_report = client.get(
        f"/api/analysis/reports/{analysis_id}.json",
        headers=headers,
    )
    assert json_report.status_code == 200
    assert "score" in json_report.get_json()
