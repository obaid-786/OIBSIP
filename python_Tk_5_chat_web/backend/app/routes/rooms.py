from flask import Blueprint, jsonify, request, session

from ..models import Room, RoomMember, db


rooms_bp = Blueprint("rooms", __name__)


def _current_uid() -> int | None:
    return session.get("user_id")


def _room_payload(room: Room, uid: int) -> dict:
    is_member = (
        RoomMember.query.filter_by(user_id=uid, room_id=room.id).first() is not None
    )
    member_count = RoomMember.query.filter_by(room_id=room.id).count()
    return {
        "id": room.id,
        "name": room.name,
        "created_at": room.created_at.isoformat(),
        "joined": is_member,
        "member_count": member_count,
    }


@rooms_bp.get("")
def list_rooms():
    uid = _current_uid()
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    rooms = Room.query.order_by(Room.name.asc()).all()
    return jsonify({"rooms": [_room_payload(r, uid) for r in rooms]})


@rooms_bp.post("")
def create_room():
    uid = _current_uid()
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    if not name:
        return jsonify({"error": "Room name is required"}), 400
    if len(name) > 64:
        return jsonify({"error": "Room name must be 64 characters or fewer"}), 400
    if not all(c.isalnum() or c in "_-" for c in name):
        return jsonify(
            {"error": "Room name may only contain letters, numbers, '_' and '-'"}
        ), 400

    if Room.query.filter_by(name=name).first():
        return jsonify({"error": "A room with that name already exists"}), 409

    room = Room(name=name)
    db.session.add(room)
    db.session.flush()

    db.session.add(RoomMember(user_id=uid, room_id=room.id))
    db.session.commit()

    return jsonify({"room": _room_payload(room, uid)}), 201


@rooms_bp.post("/<int:room_id>/join")
def join_room(room_id: int):
    uid = _current_uid()
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    room = db.session.get(Room, room_id)
    if not room:
        return jsonify({"error": "Room not found"}), 404

    existing = RoomMember.query.filter_by(user_id=uid, room_id=room.id).first()
    if existing:
        return jsonify({"room": _room_payload(room, uid)})

    db.session.add(RoomMember(user_id=uid, room_id=room.id))
    db.session.commit()
    return jsonify({"room": _room_payload(room, uid)}), 201