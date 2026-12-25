from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from marshmallow import ValidationError

from backend import db, jwt, limiter
from backend.auth.schemas import (
    LoginSchema,
    PasswordChangeSchema,
    ProfileSchema,
    RegistrationSchema,
)
from backend.models import Analysis, JobDescription, Resume, RevokedToken, User

auth_bp = Blueprint("auth", __name__)


@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    jti = jwt_payload["jti"]
    return db.session.scalar(db.select(RevokedToken).filter_by(jti=jti)) is not None


def validate_json(schema):
    if not request.is_json:
        raise ValidationError({"json": ["Request body must use application/json"]})
    try:
        return schema.load(request.get_json(silent=True) or {})
    except ValidationError as error:
        return error


@auth_bp.post("/register")
@limiter.limit("10 per minute")
def register():
    result = validate_json(RegistrationSchema())
    if isinstance(result, ValidationError):
        return jsonify({"error": "Validation failed", "details": result.messages}), 400

    email = result["email"].strip().lower()
    if db.session.scalar(db.select(User).filter_by(email=email)):
        return jsonify({"error": "An account with this email already exists"}), 409

    user = User(name=result["name"].strip(), email=email)
    user.set_password(result["password"])
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
@limiter.limit("10 per minute")
def login():
    result = validate_json(LoginSchema())
    if isinstance(result, ValidationError):
        return jsonify({"error": "Validation failed", "details": result.messages}), 400

    email = result["email"].strip().lower()
    user = db.session.scalar(db.select(User).filter_by(email=email))
    if not user or not user.check_password(result["password"]):
        return jsonify({"error": "Invalid email or password"}), 401

    token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": token, "user": user.to_dict()}), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():
    payload = get_jwt()
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    db.session.add(RevokedToken(jti=payload["jti"], expires_at=expires_at))
    db.session.commit()
    return jsonify({"message": "Logged out"}), 200


@auth_bp.get("/me")
@jwt_required()
def get_profile():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.patch("/me")
@jwt_required()
def update_profile():
    result = validate_json(ProfileSchema())
    if isinstance(result, ValidationError):
        return jsonify({"error": "Validation failed", "details": result.messages}), 400

    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "User not found"}), 404

    email = result["email"].strip().lower()
    existing = db.session.scalar(db.select(User).filter_by(email=email))
    if existing and existing.id != user.id:
        return jsonify({"error": "An account with this email already exists"}), 409

    user.name = result["name"].strip()
    user.email = email
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.put("/password")
@jwt_required()
def change_password():
    result = validate_json(PasswordChangeSchema())
    if isinstance(result, ValidationError):
        return jsonify({"error": "Validation failed", "details": result.messages}), 400

    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "User not found"}), 404
    if not user.check_password(result["current_password"]):
        return jsonify({"error": "Current password is incorrect"}), 401

    user.set_password(result["new_password"])
    db.session.commit()
    return jsonify({"message": "Password changed"}), 200


@auth_bp.delete("/me")
@jwt_required()
def delete_account():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "User not found"}), 404

    payload = get_jwt()
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    db.session.add(RevokedToken(jti=payload["jti"], expires_at=expires_at))
    db.session.execute(db.delete(Analysis).where(Analysis.user_id == user.id))
    db.session.execute(db.delete(Resume).where(Resume.user_id == user.id))
    db.session.execute(db.delete(JobDescription).where(JobDescription.user_id == user.id))
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "Account deleted"}), 200
