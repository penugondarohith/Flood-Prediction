import os
from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify
from flask_cors import CORS

try:
    from .config.settings import get_config
    from .routes.api import api_blueprint
    from .utils.errors import register_error_handlers
    from .routes.environment_routes import environment_blueprint
    from .routes.prediction_routes import prediction_blueprint
    from .routes.flood_routes import flood_blueprint
    from .routes.monitoring_routes import monitoring_blueprint
    from .routes.geospatial_routes import locations_blueprint, flood_risk_blueprint
    from .services.monitoring_store import MonitoringStore
    from .services.monitoring_scheduler import start_scheduler
except ImportError:
    from config.settings import get_config
    from routes.api import api_blueprint
    from utils.errors import register_error_handlers
    from routes.environment_routes import environment_blueprint
    from routes.prediction_routes import prediction_blueprint
    from routes.flood_routes import flood_blueprint
    from routes.monitoring_routes import monitoring_blueprint
    from routes.geospatial_routes import locations_blueprint, flood_risk_blueprint
    from services.monitoring_store import MonitoringStore
    from services.monitoring_scheduler import start_scheduler


def create_app(config_name=None, overrides=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))
    if overrides:
        app.config.update(overrides)

    MonitoringStore(app.config["MONITORING_DATABASE_PATH"]).initialize()

    allowed_origins = [
        origin.strip()
        for origin in app.config["CORS_ALLOWED_ORIGINS"].split(",")
        if origin.strip()
    ]
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, supports_credentials=False)

    app.register_blueprint(api_blueprint)
    app.register_blueprint(environment_blueprint)
    app.register_blueprint(prediction_blueprint)
    app.register_blueprint(flood_blueprint)
    app.register_blueprint(monitoring_blueprint)
    app.register_blueprint(locations_blueprint)
    app.register_blueprint(flood_risk_blueprint)
    register_error_handlers(app)
    start_scheduler(app)

    @app.get("/")
    def application_info():
        return jsonify({
            "name": "Environmental Flood Detection & Geospatial Prediction System",
            "status": "Phase 5 monitoring foundation; model-driven flood predictions remain gated",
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
