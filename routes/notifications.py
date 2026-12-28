from flask import Blueprint, flash, redirect, render_template, session, url_for

from auth import student_required
from database import get_db_connection


notification_bp = Blueprint("notifications", __name__)


@notification_bp.route("/found_lost_item/<int:item_id>", methods=["POST"])
def found_lost_item(item_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    item = conn.execute("""
        SELECT id, user_id, title, item_type, status
        FROM items
        WHERE id = ?
    """, (item_id,)).fetchone()

    if not item or item["item_type"] != "Lost" or item["status"] != "Active":
        conn.close()
        flash("This Lost Item Alert is no longer available!")
        return redirect(url_for("student.dashboard"))
    if item["user_id"] == session["user_id"]:
        conn.close()
        flash("You cannot respond to your own Lost Item!")
        return redirect(url_for("student.dashboard"))

    message = (
        session["user_name"]
        + " says they found your lost item: "
        + item["title"]
    )
    existing = conn.execute("""
        SELECT id
        FROM notifications
        WHERE user_id = ?
        AND item_id = ?
        AND message = ?
    """, (
        item["user_id"],
        item_id,
        message,
    )).fetchone()

    if not existing:
        conn.execute("""
            INSERT INTO notifications
            (user_id, message, item_id, sender_id)
            VALUES (?, ?, ?, ?)
        """, (
            item["user_id"],
            message,
            item_id,
            session["user_id"],
        ))
        conn.commit()
        flash("The owner has been notified!")
    else:
        flash("You have already notified the owner!")

    conn.close()
    return redirect(url_for("student.dashboard"))


@notification_bp.route("/notifications")
def notifications():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    user_notifications = conn.execute("""
        SELECT
            notifications.*,
            users.name AS sender_name,
            users.email AS sender_email
        FROM notifications
        LEFT JOIN users
        ON users.id = notifications.sender_id
        WHERE notifications.user_id = ?
        ORDER BY notifications.created_at DESC
    """, (session["user_id"],)).fetchall()

    conn.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE user_id = ?
    """, (session["user_id"],))
    conn.commit()
    conn.close()

    return render_template(
        "notifications.html",
        notifications=user_notifications,
    )

