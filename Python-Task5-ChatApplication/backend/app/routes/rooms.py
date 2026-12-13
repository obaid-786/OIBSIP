from flask import Blueprint, jsonify, request, session

from .. import socketio
from ..models import (
    ROLE_ADMIN,
    ROLE_MEMBER,
    STATUS_APPROVED,
    STATUS_PENDING,
    Room,
    RoomMember,
    User,
    db,
)
from ..sockets.events import active_users, evict_user_from_room


rooms_bp = Blueprint("rooms", __name__)


# ---------------------------------------------------------------- helpers


def _current_uid() -> int | None:
    return session.get("user_id")


def _get_membership(uid: int, room_id: int) -> RoomMember | None:
    return RoomMember.query.filter_by(user_id=uid, room_id=room_id).first()


def _is_approved_member(uid: int, room_id: int) -> bool:
    m = _get_membership(uid, room_id)
    return m is not None and m.status == STATUS_APPROVED


def _is_admin(uid: int, room_id: int) -> bool:
    m = _get_membership(uid, room_id)
    return m is not None and m.status == STATUS_APPROVED and m.role == ROLE_ADMIN


def _room_payload(room: Room, uid: int) -> dict:
    m = _get_membership(uid, room.id)
    my_status = m.status if m else None
    is_admin = bool(m and m.status == STATUS_APPROVED and m.role == ROLE_ADMIN)

    member_count = RoomMember.query.filter_by(
        room_id=room.id, status=STATUS_APPROVED
    ).count()
    pending_count = (
        RoomMember.query.filter_by(room_id=room.id, status=STATUS_PENDING).count()
        if is_admin
        else 0
    )
    return {
        "id": room.id,
        "name": room.name,
        "created_at": room.created_at.isoformat(),
        "joined": my_status == STATUS_APPROVED,
        "my_status": my_status,  # None | "pending" | "approved"
        "is_admin": is_admin,
        "member_count": member_count,
        "pending_count": pending_count,
    }


def _unauthorized():
    return jsonify({"error": "Unauthorized"}), 401


# ------------------------------------------------------------ list/create


@rooms_bp.get("")
def list_rooms():
    uid = _current_uid()
    if not uid:
        return _unauthorized()

    rooms = Room.query.order_by(Room.name.asc()).all()
    return jsonify({"rooms": [_room_payload(r, uid) for r in rooms]})


@rooms_bp.post("")
def create_room():
    uid = _current_uid()
    if not uid:
        return _unauthorized()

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

    room = Room(name=name, created_by=uid)
    db.session.add(room)
    db.session.flush()

    # The creator automatically becomes the room's admin.
    db.session.add(
        RoomMember(
            user_id=uid, room_id=room.id, role=ROLE_ADMIN, status=STATUS_APPROVED
        )
    )
    db.session.commit()

    return jsonify({"room": _room_payload(room, uid)}), 201


# ------------------------------------------------------------ join request


@rooms_bp.post("/<int:room_id>/join")
def join_room(room_id: int):
    """Ask to join a room. Creates a pending request the admin must approve."""
    uid = _current_uid()
    if not uid:
        return _unauthorized()

    room = db.session.get(Room, room_id)
    if not room:
        return jsonify({"error": "Room not found"}), 404

    existing = _get_membership(uid, room.id)
    if existing:
        # Already approved, or already waiting: nothing new to create.
        return jsonify({"room": _room_payload(room, uid)})

    db.session.add(
        RoomMember(
            user_id=uid, room_id=room.id, role=ROLE_MEMBER, status=STATUS_PENDING
        )
    )
    db.session.commit()

    requester = db.session.get(User, uid)
    admins = RoomMember.query.filter_by(
        room_id=room.id, role=ROLE_ADMIN, status=STATUS_APPROVED
    ).all()
    for admin in admins:
        socketio.emit(
            "join_request",
            {
                "room_id": room.id,
                "room_name": room.name,
                "user": {"id": requester.id, "username": requester.username},
            },
            to=f"user_{admin.user_id}",
        )

    return jsonify({"room": _room_payload(room, uid)}), 201


# ------------------------------------------------------- members / requests


@rooms_bp.get("/<int:room_id>/members")
def list_members(room_id: int):
    uid = _current_uid()
    if not uid:
        return _unauthorized()
    if not _is_approved_member(uid, room_id):
        return jsonify({"error": "You are not a member of this room"}), 403

    online_ids = {
        info["user_id"]
        for info in active_users.values()
        if info.get("room_id") == room_id
    }

    rows = RoomMember.query.filter_by(room_id=room_id, status=STATUS_APPROVED).all()
    members = [
        {
            "user_id": m.user_id,
            "username": m.user.username if m.user else "unknown",
            "role": m.role,
            "online": m.user_id in online_ids,
            "joined_at": m.joined_at.isoformat(),
        }
        for m in rows
    ]
    members.sort(key=lambda x: (x["role"] != ROLE_ADMIN, x["username"].lower()))

    return jsonify(
        {
            "members": members,
            "total": len(members),
            "online": sum(1 for x in members if x["online"]),
        }
    )


@rooms_bp.get("/<int:room_id>/requests")
def list_requests(room_id: int):
    uid = _current_uid()
    if not uid:
        return _unauthorized()
    if not _is_admin(uid, room_id):
        return jsonify({"error": "Only the room admin can do this"}), 403

    rows = (
        RoomMember.query.filter_by(room_id=room_id, status=STATUS_PENDING)
        .order_by(RoomMember.joined_at.asc())
        .all()
    )
    return jsonify(
        {
            "requests": [
                {
                    "user_id": m.user_id,
                    "username": m.user.username if m.user else "unknown",
                    "requested_at": m.joined_at.isoformat(),
                }
                for m in rows
            ]
        }
    )


def _pending_request(room_id: int, target_uid: int) -> RoomMember | None:
    m = _get_membership(target_uid, room_id)
    if m and m.status == STATUS_PENDING:
        return m
    return None


@rooms_bp.post("/<int:room_id>/requests/<int:target_uid>/approve")
def approve_request(room_id: int, target_uid: int):
    uid = _current_uid()
    if not uid:
        return _unauthorized()
    if not _is_admin(uid, room_id):
        return jsonify({"error": "Only the room admin can do this"}), 403

    room = db.session.get(Room, room_id)
    pending = _pending_request(room_id, target_uid)
    if not room or not pending:
        return jsonify({"error": "Join request not found"}), 404

    pending.status = STATUS_APPROVED
    db.session.commit()

    socketio.emit(
        "request_approved",
        {"room": _room_payload(room, target_uid)},
        to=f"user_{target_uid}",
    )
    socketio.emit("members_changed", {"room_id": room_id}, to=f"room_{room_id}")
    return jsonify({"message": "Request approved"})


@rooms_bp.post("/<int:room_id>/requests/<int:target_uid>/reject")
def reject_request(room_id: int, target_uid: int):
    uid = _current_uid()
    if not uid:
        return _unauthorized()
    if not _is_admin(uid, room_id):
        return jsonify({"error": "Only the room admin can do this"}), 403

    room = db.session.get(Room, room_id)
    pending = _pending_request(room_id, target_uid)
    if not room or not pending:
        return jsonify({"error": "Join request not found"}), 404

    db.session.delete(pending)
    db.session.commit()

    socketio.emit(
        "request_rejected",
        {"room_id": room_id, "room_name": room.name},
        to=f"user_{target_uid}",
    )
    return jsonify({"message": "Request rejected"})


@rooms_bp.delete("/<int:room_id>/members/<int:target_uid>")
def remove_member(room_id: int, target_uid: int):
    """Admin kicks a member out of the room."""
    uid = _current_uid()
    if not uid:
        return _unauthorized()
    if not _is_admin(uid, room_id):
        return jsonify({"error": "Only the room admin can do this"}), 403
    if target_uid == uid:
        return jsonify({"error": "You cannot remove yourself"}), 400

    room = db.session.get(Room, room_id)
    target = _get_membership(target_uid, room_id)
    if not room or not target or target.status != STATUS_APPROVED:
        return jsonify({"error": "Member not found"}), 404
    if target.role == ROLE_ADMIN:
        return jsonify({"error": "You cannot remove an admin"}), 400

    db.session.delete(target)
    db.session.commit()

    # Drop the user's live sockets out of the room right away.
    evict_user_from_room(socketio, target_uid, room_id)
    socketio.emit(
        "removed_from_room",
        {"room_id": room_id, "room_name": room.name},
        to=f"user_{target_uid}",
    )
    socketio.emit("members_changed", {"room_id": room_id}, to=f"room_{room_id}")
    return jsonify({"message": "Member removed"})


# ------------------------------------------------------------ delete room


@rooms_bp.delete("/<int:room_id>")
def delete_room(room_id: int):
    uid = _current_uid()
    if not uid:
        return _unauthorized()

    room = db.session.get(Room, room_id)
    if not room:
        return jsonify({"error": "Room not found"}), 404
    if not _is_admin(uid, room_id):
        return jsonify({"error": "Only the room admin can delete this room"}), 403

    name = room.name
    user_ids = [m.user_id for m in room.members]

    db.session.delete(room)  # cascades to members and messages
    db.session.commit()

    for member_uid in user_ids:
        evict_user_from_room(socketio, member_uid, room_id)
        socketio.emit(
            "room_deleted",
            {"room_id": room_id, "room_name": name},
            to=f"user_{member_uid}",
        )
    return jsonify({"message": "Room deleted"})
