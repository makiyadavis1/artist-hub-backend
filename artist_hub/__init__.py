
from flask import Flask, jsonify
from dotenv import load_dotenv
from artist_hub.health import health
from artist_hub import models
from artist_hub.routes import main

load_dotenv()

from artist_hub.extensions import db, migrate
from artist_hub.config import (
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig
)

config_map = {
    "dev": DevelopmentConfig,
    "test": TestingConfig,
    "prod": ProductionConfig
}


def create_app(config_name="dev"):
    app = Flask(__name__)

    app.config.from_object(config_map[config_name])

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(health)
    app.register_blueprint(main)

    # Centralized JSON error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "code": "BAD_REQUEST",
            "message": "The request could not be processed"
        }), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "code": "UNAUTHORIZED",
            "message": "Authentication is required"
        }), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You do not have permission to access this resource"
        }), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Resource not found"
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "code": "METHOD_NOT_ALLOWED",
            "message": "This HTTP method is not allowed for this endpoint"
        }), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred"
        }), 500

    return app
