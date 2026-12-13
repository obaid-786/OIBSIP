from flask import Blueprint, jsonify, request, session

from ..models import User, db


auth_bp = Blueprint("auth", __name__)


def _validate_username(username: str) -> str | None:
    if not username:
        return "Username is required"
    if len(username) < 3 or len(username) > 32:
        return "Username must be between 3 and 32 characters"
    if not all(c.isalnum() or c in "_-" for c in username):
        return "Username may only contain letters, numbers, '_' and '-'"
    return None


def _validate_password(password: str) -> str | None:
    if not password:
        return "Password is required"
    if len(password) < 6:
        return "Password must be at least 6 characters"
    if len(password) > 128:
        return "Password is too long"
    return None


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    err = _validate_username(username) or _validate_password(password)
    if err:
        return jsonify({"error": err}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username is already taken"}), 409

    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    session.permanent = True
    session["user_id"] = user.id

    return jsonify({"user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid username or password"}), 401

    session.permanent = True
    session["user_id"] = user.id

    return jsonify({"user": user.to_dict()})


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@auth_bp.get("/me")
def me():
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    user = db.session.get(User, uid)
    if not user:
        session.clear()
        return jsonify({"error": "Unauthorized"}), 401

    return jsonify({"user": user.to_dict()})