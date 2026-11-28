from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Notification
from app.utils.auth import login_required, get_current_user

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("", methods=["GET"])
@notifications_bp.route("/", methods=["GET"])
@login_required
def list_notifications():
    """Retrieve all notifications for the current authenticated user."""
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "error": "Unauthorized", "message": "Sign in required."}), 401

    notifs = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(30).all()
    unread_count = sum(1 for n in notifs if not n.is_read)

    return jsonify({
        "success": True,
        "data": {
            "unread_count": unread_count,
            "notifications": [n.to_dict() for n in notifs],
        },
        "message": "Notifications retrieved successfully."
    }), 200


@notifications_bp.route("/<int:notif_id>/read", methods=["PATCH", "POST"])
@login_required
def mark_notification_read(notif_id: int):
    """Mark a specific notification as read."""
    user = get_current_user()
    notif = Notification.query.filter_by(id=notif_id, user_id=user.id).first()
    if not notif:
        return jsonify({"success": False, "error": "NotFound", "message": "Notification not found."}), 404

    notif.is_read = True
    db.session.commit()

    return jsonify({
        "success": True,
        "data": notif.to_dict(),
        "message": "Notification marked as read."
    }), 200


@notifications_bp.route("/read-all", methods=["PATCH", "POST"])
@notifications_bp.route("/mark-all-read", methods=["PATCH", "POST"])
@login_required
def mark_all_notifications_read():
    """Mark all notifications for the user as read."""
    user = get_current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "All notifications marked as read."
    }), 200
