import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

try:
    from .config.settings import get_config
    from .routes.api import api_blueprint
    from .utils.errors import register_error_handlers
except ImportError:
    from config.settings import get_config
    from routes.api import api_blueprint
    from utils.errors import register_error_handlers


load_dotenv()


def create_app(config_name=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    allowed_origins = [
        origin.strip()
        for origin in app.config["CORS_ALLOWED_ORIGINS"].split(",")
        if origin.strip()
    ]
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, supports_credentials=False)

    app.register_blueprint(api_blueprint)
    register_error_handlers(app)

    @app.get("/")
    def application_info():
        return jsonify({
            "name": "Environmental Flood Detection & Geospatial Prediction System",
            "status": "Phase 1 foundation",
            "apiBase": "/api",
            "documentation": "/api/project-info",
        })

    return app


app = create_app(os.getenv("FLASK_ENV", "development"))


if __name__ == "__main__":
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
