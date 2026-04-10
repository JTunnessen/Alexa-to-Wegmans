from flask import Flask

from app.config import Settings, load_settings


def create_app(settings: Settings = None) -> Flask:
    app = Flask(__name__)

    if settings is None:
        settings = load_settings()

    app.config["SETTINGS"] = settings
    # flask-ask-sdk reads these keys for request verification
    app.config["VERIFY_SIGNATURE_APP_CONFIG"] = settings.VERIFY_SIGNATURE
    app.config["VERIFY_TIMESTAMP_APP_CONFIG"] = settings.VERIFY_TIMESTAMP

    # Alexa skill endpoint (/alexa)
    from app.alexa.skill import build_skill_adapter
    skill_adapter = build_skill_adapter(settings)
    skill_adapter.register(app=app, route="/alexa")

    # Health check + internal webhook
    from app.routes.health import health_bp
    from app.routes.webhook import webhook_bp
    app.register_blueprint(health_bp)
    app.register_blueprint(webhook_bp)

    return app
