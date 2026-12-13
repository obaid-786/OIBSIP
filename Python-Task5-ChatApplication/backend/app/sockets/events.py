from flask import request, session
from flask_socketio import SocketIO, emit, join_room, leave_room

from ..models import STATUS_APPROVED, Message, RoomMember, User, db
from ..utils.emoji import convert_emoji


# In-memory presence map: sid -> {user_id, username, room_id}
active_users: dict[str, dict] = {}


def _is_approved_member(uid: int, room_id: int) -> bool:
    membership = RoomMember.query.filter_by(user_id=uid, room_id=room_id).first()
    return membership is not None and membership.status == STATUS_APPROVED


def evict_user_from_room(socketio: SocketIO, user_id: int, room_id: int) -> None:
    """Remove every live socket of `user_id` from the room's Socket.IO group.

    Used when an admin kicks a member or deletes a room, so the user stops
    receiving messages immediately instead of only after a reconnect.
    """
    for sid, info in list(active_users.items()):
        if info.get("user_id") != user_id:
            continue
        if info.get("room_id") == room_id:
            info["room_id"] = None
        try:
            socketio.server.leave_room(sid, f"room_{room_id}", namespace="/")
        except Exception:  # noqa: BLE001 - socket may already be gone
            pass


def register_socket_events(socketio: SocketIO) -> None:

    @socketio.on("connect")
    def on_connect(auth=None):  # noqa: ARG001 (auth arg required by Socket.IO)
        uid = session.get("user_id")
        if not uid:
            return False  # reject connection

        user = db.session.get(User, uid)
        if not user:
            return False

        active_users[request.sid] = {
            "user_id": user.id,
            "username": user.username,
            "room_id": None,
        }
        # Personal group, used for join requests, approvals, kicks, etc.
        join_room(f"user_{user.id}")
        emit("connected", {"user_id": user.id, "username": user.username})

    @socketio.on("enter_room")
    def on_enter_room(data):
        info = active_users.get(request.sid)
        uid = session.get("user_id")
        if not info or not uid:
            return

        try:
            room_id = int((data or {}).get("room_id"))
        except (TypeError, ValueError, AttributeError):
            return

        if not _is_approved_member(uid, room_id):
            emit("error", {"error": "You are not a member of this room"})
            return

        prev = info.get("room_id")
        if prev and prev != room_id:
            leave_room(f"room_{prev}")
            emit(
                "user_left",
                {"username": info["username"], "room_id": prev},
                to=f"room_{prev}",
            )

        info["room_id"] = room_id
        join_room(f"room_{room_id}")
        emit(
            "user_joined",
            {"username": info["username"], "room_id": room_id},
            to=f"room_{room_id}",
            include_self=False,
        )

    @socketio.on("leave_room")
    def on_leave_room():
        info = active_users.get(request.sid)
        if not info or not info.get("room_id"):
            return

        rid = info["room_id"]
        leave_room(f"room_{rid}")
        emit(
            "user_left",
            {"username": info["username"], "room_id": rid},
            to=f"room_{rid}",
            include_self=False,
        )
        info["room_id"] = None

    @socketio.on("send_message")
    def on_send_message(data):
        info = active_users.get(request.sid)
        uid = session.get("user_id")
        if not info or not uid:
            emit("error", {"error": "Unauthorized"})
            return

        try:
            room_id = int((data or {}).get("room_id"))
        except (TypeError, ValueError, AttributeError):
            return

        content = ((data or {}).get("content") or "").strip()
        if not content or len(content) > 2000:
            emit("error", {"error": "Message must be between 1 and 2000 characters"})
            return

        if info.get("room_id") != room_id:
            emit("error", {"error": "You are not currently inside this room"})
            return

        if not _is_approved_member(uid, room_id):
            emit("error", {"error": "You are not a member of this room"})
            return

        content = convert_emoji(content)

        msg = Message(user_id=uid, room_id=room_id, content=content)
        db.session.add(msg)
        db.session.commit()

        emit("new_message", msg.to_dict(), to=f"room_{room_id}")

    @socketio.on("disconnect")
    def on_disconnect(*_args):
        info = active_users.pop(request.sid, None)
        if info and info.get("room_id"):
            rid = info["room_id"]
            socketio.emit(
                "user_left",
                {"username": info["username"], "room_id": rid},
                to=f"room_{rid}",
            )
