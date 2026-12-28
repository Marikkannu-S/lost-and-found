from flask import Blueprint, flash, redirect, render_template, session, url_for

from auth import student_required
from database import get_db_connection


student = Blueprint("student", __name__)


@student.route("/dashboard")
@student_required
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if session.get("role") not in ["student", "admin"]:
        flash("Access denied!")
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    unread_count = conn.execute("""
        SELECT COUNT(*)
        FROM notifications
        WHERE user_id = ? AND is_read = 0
    """, (session["user_id"],)).fetchone()[0]

    lost_alerts = conn.execute("""
        SELECT
            items.id,
            items.title,
            items.description,
            items.category,
            items.location,
            items.image,
            items.created_at,
            users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.item_type = 'Lost'
        AND items.status = 'Active'
        AND items.user_id != ?
        ORDER BY items.created_at DESC
    """, (session["user_id"],)).fetchall()
    total_reported = conn.execute(
        "SELECT COUNT(*) FROM items WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()[0]
    lost_items = conn.execute(
        "SELECT COUNT(*) FROM items WHERE user_id = ? AND item_type = 'Lost'",
        (session["user_id"],),
    ).fetchone()[0]
    found_items = conn.execute(
        "SELECT COUNT(*) FROM items WHERE user_id = ? AND item_type = 'Found'",
        (session["user_id"],),
    ).fetchone()[0]
    active_claims = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE user_id = ? AND status = 'Pending'",
        (session["user_id"],),
    ).fetchone()[0]
    recent_items = conn.execute("""
        SELECT items.*, users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.status = 'Active'
        ORDER BY items.created_at DESC
        LIMIT 6
    """).fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        unread_count=unread_count,
        lost_alerts=lost_alerts,
        total_reported=total_reported,
        lost_items=lost_items,
        found_items=found_items,
        active_claims=active_claims,
        recent_items=recent_items,
    )


@student.route("/profile")
@student_required
def profile():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    user = conn.execute("""
        SELECT name, email, designation, department, study_year,
               register_number, employee_id, identity_details
        FROM users
        WHERE id = ?
    """, (session["user_id"],)).fetchone()

    total_items = conn.execute(
        "SELECT COUNT(*) FROM items WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()[0]
    total_claims = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()[0]
    conn.close()

    return render_template(
        "profile.html",
        user=user,
        total_items=total_items,
        total_claims=total_claims,
    )


@student.route("/leaderboard")
@student_required
def leaderboard():
    conn = get_db_connection()
    leaders = conn.execute("""
        SELECT id, name, points,
        (SELECT COUNT(*) FROM items i
         WHERE i.user_id=users.id
         AND i.item_type='Found'
         AND i.status='Returned') AS returned_count
        FROM users
        WHERE role='student'
        ORDER BY points DESC, name ASC
        LIMIT 50
    """).fetchall()
    my_points = conn.execute(
        "SELECT COALESCE(points,0) FROM users WHERE id=?",
        (session["user_id"],),
    ).fetchone()[0]
    conn.close()
    return render_template(
        "leaderboard.html",
        leaders=leaders,
        my_points=my_points,
    )

