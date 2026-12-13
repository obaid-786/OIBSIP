from flask import Blueprint, jsonify, session

from ..models import STATUS_APPROVED, Message, RoomMember


messages_bp = Blueprint("messages", __name__)


@messages_bp.get("/<int:room_id>")
def get_messages(room_id: int):
    uid = session.get("user_id")
    if not uid:
        return jsonify({"error": "Unauthorized"}), 401

    membership = RoomMember.query.filter_by(user_id=uid, room_id=room_id).first()
    if not membership or membership.status != STATUS_APPROVED:
        return jsonify({"error": "You are not a member of this room"}), 403

    msgs = (
        Message.query.filter_by(room_id=room_id)
        .order_by(Message.timestamp.asc())
        .limit(500)
        .all()
    )
    return jsonify({"messages": [m.to_dict() for m in msgs]})