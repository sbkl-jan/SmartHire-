import csv
import io

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select

from backend import db
from backend.analysis.matching_service import calculate_match, extract_job_requirements
from backend.models import Analysis, JobDescription, Resume, User

analysis_bp = Blueprint("analysis", __name__)


def current_user():
    return db.session.get(User, int(get_jwt_identity()))


@analysis_bp.post("/jobs")
@jwt_required()
def create_job():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    text = str(data.get("text", "")).strip()

    if not user:
        return jsonify({"error": "User not found"}), 404
    if not 2 <= len(title) <= 255:
        return jsonify({"error": "Job title must be 2-255 characters"}), 400
    if len(text) < 20:
        return jsonify({"error": "Job description must contain at least 20 characters"}), 400

    job = JobDescription(
        user_id=user.id,
        title=title,
        text=text,
        extracted_data=extract_job_requirements(text),
    )
    db.session.add(job)
    db.session.commit()
    return jsonify({"job": job_to_dict(job)}), 201


@analysis_bp.get("/jobs")
@jwt_required()
def list_jobs():
    user = current_user()
    jobs = db.session.scalars(
        select(JobDescription)
        .where(JobDescription.user_id == user.id)
        .order_by(JobDescription.created_at.desc())
    ).all()
    return jsonify({"jobs": [job_to_dict(job) for job in jobs]})


@analysis_bp.post("/compare")
@jwt_required()
def compare_resume_job():
    user = current_user()
    data = request.get_json(silent=True) or {}
    resume = db.session.get(Resume, int(data.get("resume_id") or 0))
    job = db.session.get(JobDescription, int(data.get("job_id") or 0))

    if not resume or not user or resume.user_id != user.id:
        return jsonify({"error": "Resume not found"}), 404
    if not job or job.user_id != user.id:
        return jsonify({"error": "Job description not found"}), 404

    result = calculate_match(
        resume.extracted_text,
        resume.structured_data,
        job.text,
        job.extracted_data,
    )
    analysis = Analysis(
        user_id=user.id,
        resume_id=resume.id,
        job_id=job.id,
        score=result["score"],
        result=result,
    )
    db.session.add(analysis)
    db.session.commit()

    return jsonify({
        "analysis": analysis_to_dict(analysis),
        "resume": resume_to_dict(resume),
        "job": job_to_dict(job),
    }), 201


@analysis_bp.get("/history")
@jwt_required()
def history():
    user = current_user()
    analyses = db.session.scalars(
        select(Analysis)
        .where(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc())
    ).all()

    output = []
    for analysis in analyses:
        resume = db.session.get(Resume, analysis.resume_id)
        job = db.session.get(JobDescription, analysis.job_id)
        item = analysis_to_dict(analysis)
        item["resume_name"] = resume.original_name if resume else "Deleted resume"
        item["job_title"] = job.title if job else "Deleted job"
        output.append(item)
    return jsonify({"analyses": output})


@analysis_bp.post("/compare-multiple")
@jwt_required()
def compare_multiple():
    user = current_user()
    data = request.get_json(silent=True) or {}
    resume_id = int(data.get("resume_id") or 0)
    job_ids = data.get("job_ids") or []

    resume = db.session.get(Resume, resume_id)
    if not resume or not user or resume.user_id != user.id:
        return jsonify({"error": "Resume not found"}), 404
    if not isinstance(job_ids, list) or not job_ids:
        return jsonify({"error": "At least one job_id is required"}), 400
    if len(job_ids) > 20:
        return jsonify({"error": "A maximum of 20 opportunities can be compared"}), 400

    comparisons = []
    for raw_job_id in job_ids:
        job = db.session.get(JobDescription, int(raw_job_id))
        if not job or job.user_id != user.id:
            continue
        result = calculate_match(
            resume.extracted_text,
            resume.structured_data,
            job.text,
            job.extracted_data,
        )
        analysis = Analysis(
            user_id=user.id,
            resume_id=resume.id,
            job_id=job.id,
            score=result["score"],
            result=result,
        )
        db.session.add(analysis)
        db.session.flush()
        comparisons.append({
            "job": job_to_dict(job),
            "analysis": analysis_to_dict(analysis),
        })

    db.session.commit()
    comparisons.sort(key=lambda item: item["analysis"]["score"], reverse=True)
    return jsonify({"comparisons": comparisons}), 201


@analysis_bp.get("/reports/<int:analysis_id>.json")
@jwt_required()
def export_json(analysis_id):
    analysis = owner_analysis(analysis_id)
    if isinstance(analysis, tuple):
        return analysis
    return Response(
        jsonify(build_report(analysis)).get_data(),
        mimetype="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="smarthire-analysis-{analysis_id}.json"',
        },
    )


@analysis_bp.get("/reports/<int:analysis_id>.csv")
@jwt_required()
def export_csv(analysis_id):
    analysis = owner_analysis(analysis_id)
    if isinstance(analysis, tuple):
        return analysis

    report = build_report(analysis)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Field", "Value"])
    writer.writerow(["Job", report["job_title"]])
    writer.writerow(["Resume", report["resume_name"]])
    writer.writerow(["Score", report["score"]])
    writer.writerow(["Matched skills", "; ".join(report["matched_skills"])])
    writer.writerow(["Missing skills", "; ".join(report["missing_skills"])])
    writer.writerow(["Formula", report["formula"]])
    writer.writerow([])
    writer.writerow(["Suggestions"])
    for suggestion in report["suggestions"]:
        writer.writerow([suggestion])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="smarthire-analysis-{analysis_id}.csv"',
        },
    )


def owner_analysis(analysis_id):
    user = current_user()
    analysis = db.session.get(Analysis, analysis_id)
    if not analysis or not user or analysis.user_id != user.id:
        return jsonify({"error": "Analysis not found"}), 404
    return analysis


def build_report(analysis):
    resume = db.session.get(Resume, analysis.resume_id)
    job = db.session.get(JobDescription, analysis.job_id)
    return {
        "analysis_id": analysis.id,
        "created_at": analysis.created_at.isoformat(),
        "resume_name": resume.original_name if resume else "Deleted resume",
        "job_title": job.title if job else "Deleted job",
        "score": analysis.score,
        "matched_skills": analysis.result.get("matched_skills", []),
        "missing_skills": analysis.result.get("missing_skills", []),
        "skill_coverage": analysis.result.get("skill_coverage"),
        "text_similarity": analysis.result.get("text_similarity"),
        "formula": analysis.result.get("formula"),
        "suggestions": analysis.result.get("suggestions", []),
    }


def job_to_dict(job):
    return {
        "id": job.id,
        "title": job.title,
        "text": job.text,
        "extracted": job.extracted_data,
        "created_at": job.created_at.isoformat(),
    }


def resume_to_dict(resume):
    return {
        "id": resume.id,
        "original_name": resume.original_name,
        "skills": resume.structured_data.get("skills", []),
    }


def analysis_to_dict(analysis):
    return {
        "id": analysis.id,
        "resume_id": analysis.resume_id,
        "job_id": analysis.job_id,
        "score": analysis.score,
        "result": analysis.result,
        "created_at": analysis.created_at.isoformat(),
    }
