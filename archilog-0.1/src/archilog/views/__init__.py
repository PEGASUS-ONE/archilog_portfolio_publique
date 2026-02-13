from flask import Flask


def create_app():
    app = Flask(__name__)
    from archilog.views.web import web_ui
    from archilog.views.api import api_bp, spec
    app.register_blueprint(api_bp)
    app.register_blueprint(web_ui)
    app.config.from_prefixed_env(prefix="ARCHILOG_FLASK")
    spec.register(app)
    return app

