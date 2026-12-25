from datetime import timedelta
import os

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended.exceptions import JWTExtendedException
from werkzeug.exceptions import TooManyRequests
from backend import db, jwt, limiter, migrate
from backend.auth.routes import auth_bp
from backend.resumes.routes import resumes_bp
from backend.analysis.routes import analysis_bp


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///smarthire.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.getenv("SECRET_KEY", "development-only-secret-change-me"),
        JWT_SECRET_KEY=os.getenv(
            "JWT_SECRET_KEY", "development-only-jwt-secret-change-me"
        ),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(minutes=30),
        JSON_SORT_KEYS=False,
        RATELIMIT_STORAGE_URI=os.getenv("RATE_LIMIT_STORAGE_URL", "memory://"),
        RATELIMIT_HEADERS_ENABLED=True,
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    limiter.init_app(app)

    if os.getenv("FLASK_ENV") == "production":
        placeholder_secrets = {
            "development-only-secret-change-me",
            "development-only-jwt-secret-change-me",
        }
        if app.config["SECRET_KEY"] in placeholder_secrets:
            raise RuntimeError("SECRET_KEY must be configured in production.")
        if app.config["JWT_SECRET_KEY"] in placeholder_secrets:
            raise RuntimeError("JWT_SECRET_KEY must be configured in production.")
        if len(app.config["SECRET_KEY"]) < 32:
            raise RuntimeError("SECRET_KEY must be at least 32 characters.")
        if len(app.config["JWT_SECRET_KEY"]) < 32:
            raise RuntimeError("JWT_SECRET_KEY must be at least 32 characters.")

    origins = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:5174,http://127.0.0.1:5174",
        ).split(",")
        if origin.strip()
    ]
    CORS(app, resources={r"/api/*": {"origins": origins}}, supports_credentials=True)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(resumes_bp, url_prefix="/api/resumes")
    app.register_blueprint(analysis_bp, url_prefix="/api/analysis")

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if os.getenv("FLASK_ENV") == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled server error")
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(TooManyRequests)
    def rate_limited(error):
        return jsonify({"error": "Too many requests. Please try again later."}), 429

    @app.errorhandler(JWTExtendedException)
    def invalid_token(error):
        return jsonify({"error": "Authentication is required or has expired"}), 401

    with app.app_context():
        from backend import models  # noqa: F401

    return app

