import os

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO

from .config import Config
from .models import db


socketio = SocketIO()


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    # Ensure the instance folder exists (for SQLite file)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    CORS(
        app,
        supports_credentials=True,
        origins=[app.config["FRONTEND_URL"]],
        allow_headers=["Content-Type"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    socketio.init_app(
        app,
        cors_allowed_origins=[app.config["FRONTEND_URL"]],
        manage_session=False,  # use the Flask session cookie for socket auth
    )

    # Register blueprints
    from .routes.auth import auth_bp
    from .routes.rooms import rooms_bp
    from .routes.messages import messages_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(rooms_bp, url_prefix="/api/rooms")
    app.register_blueprint(messages_bp, url_prefix="/api/messages")

    # Register Socket.IO handlers
    from .sockets.events import register_socket_events

    register_socket_events(socketio)

    return app