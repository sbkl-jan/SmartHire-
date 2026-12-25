from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select

from backend import db
from backend.models import Resume, User
from backend.resumes.document_service import MAX_UPLOAD_BYTES, extract_structured_data

resumes_bp = Blueprint("resumes", __name__)


def current_user():
    return db.session.get(User, int(get_jwt_identity()))


@resumes_bp.post("/upload")
@jwt_required()
def upload_resume():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    upload = request.files.get("file")
    if not upload:
        return jsonify({"error": "A resume file is required"}), 400

    content = upload.read(MAX_UPLOAD_BYTES + 1)
    try:
        structured = extract_structured_data(
            content,
            upload.filename,
            upload.mimetype,
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        return jsonify({"error": "Unable to extract text from this document"}), 422

    extracted_text = structured.pop("_extracted_text", "")
    resume = Resume(
        user_id=user.id,
        original_name=upload.filename[:255],
        mime_type=upload.mimetype or "application/octet-stream",
        byte_size=len(content),
        extracted_text=extracted_text,
        structured_data=structured,
    )
    db.session.add(resume)
    db.session.commit()

    return jsonify({
        "resume": {
            "id": resume.id,
            "original_name": resume.original_name,
            "byte_size": resume.byte_size,
            "created_at": resume.created_at.isoformat(),
            "structured": resume.structured_data,
        }
    }), 201


@resumes_bp.get("")
@jwt_required()
def list_resumes():
    user = current_user()
    if not user:
        return jsonify({"error": "User not found"}), 404

    resumes = db.session.scalars(
        select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())
    ).all()
    return jsonify({
        "resumes": [{
            "id": resume.id,
            "original_name": resume.original_name,
            "byte_size": resume.byte_size,
            "created_at": resume.created_at.isoformat(),
            "structured": resume.structured_data,
        } for resume in resumes]
    })


@resumes_bp.delete("/<int:resume_id>")
@jwt_required()
def delete_resume(resume_id):
    user = current_user()
    resume = db.session.get(Resume, resume_id)
    if not resume or not user or resume.user_id != user.id:
        return jsonify({"error": "Resume not found"}), 404
    db.session.delete(resume)
    db.session.commit()
    return jsonify({"message": "Resume deleted"})
