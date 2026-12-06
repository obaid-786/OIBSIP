from gevent import monkey
monkey.patch_all()  # Must be the very first line executed, before importing other modules

from app import create_app, socketio
from app.models import db

app = create_app()

# Explicitly specify async_mode to ensure gevent is used
socketio.init_app(app, async_mode='gevent')

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    socketio.run(
        app,
        host="127.0.0.1",
        port=5000,
        debug=True,
        allow_unsafe_werkzeug=True,
    )