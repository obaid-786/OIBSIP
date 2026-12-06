from gevent import monkey
monkey.patch_all()

from app import create_app, socketio
from app.models import db
import os

app = create_app()

socketio.init_app(
    app,
    async_mode='gevent',
    cors_allowed_origins=[
        "https://oibsip-pearl.vercel.app"   # exact origin, no trailing slash
    ],
)

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    socketio.run(app, host="127.0.0.1", port=5000, debug=True, allow_unsafe_werkzeug=True)