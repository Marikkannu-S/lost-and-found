import os

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from database import get_db_connection


admin = Blueprint("admin", __name__)


def _require_admin():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    if session.get("role") != "admin":
        flash("Access denied! Admin only.")
        return redirect(url_for("student.dashboard"))
    return None


@admin.route("/admin")
def admin_dashboard():
    denied = _require_admin()
    if denied:
        return denied

    conn = get_db_connection()
    total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_items = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    total_claims = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    pending_claims = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE status = 'Pending'"
    ).fetchone()[0]
    approved_claims = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE status = 'Approved'"
    ).fetchone()[0]
    returned_items = conn.execute(
        "SELECT COUNT(*) FROM items WHERE status = 'Returned'"
    ).fetchone()[0]
    recent_items = conn.execute("""
        SELECT items.*, users.name
        FROM items
        LEFT JOIN users ON items.user_id = users.id
        ORDER BY items.created_at DESC
        LIMIT 5
    """).fetchall()
    pending_claim_rows = conn.execute("""
        SELECT claims.*, items.title, users.name
        FROM claims
        LEFT JOIN items ON claims.item_id = items.id
        LEFT JOIN users ON claims.user_id = users.id
        WHERE claims.status = 'Pending'
        ORDER BY claims.id DESC
        LIMIT 5
    """).fetchall()
    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_items=total_items,
        total_claims=total_claims,
        pending_claims=pending_claims,
        approved_claims=approved_claims,
        returned_items=returned_items,
        recent_items=recent_items,
        pending_claim_rows=pending_claim_rows,
    )


@admin.route("/admin/users")
def admin_users():
    denied = _require_admin()
    if denied:
        return denied

    conn = get_db_connection()
    users = conn.execute("""
        SELECT id, name, email, role, account_status
        FROM users
        ORDER BY id DESC
    """).fetchall()
    conn.close()
    return render_template("admin_users.html", users=users)


@admin.route("/admin/user/<int:user_id>/status", methods=["POST"])
def change_user_status(user_id):
    denied = _require_admin()
    if denied:
        return denied

    new_status = request.form.get("status")
    if new_status not in ["Active", "Blocked"]:
        flash("Invalid account status!")
        return redirect(url_for("admin.admin_users"))

    conn = get_db_connection()
    user = conn.execute(
        "SELECT role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user and user["role"] == "student":
        conn.execute(
            "UPDATE users SET account_status = ? WHERE id = ?",
            (new_status, user_id),
        )
        conn.commit()
        flash("Student account status updated successfully!")
    else:
        flash("Student account not found!")

    conn.close()
    return redirect(url_for("admin.admin_users"))


@admin.route("/admin/items")
def admin_items():
    denied = _require_admin()
    if denied:
        return denied

    keyword = request.args.get("keyword", "").strip()
    item_type = request.args.get("item_type", "")
    status = request.args.get("status", "")
    query = """
        SELECT items.*, users.name
        FROM items
        LEFT JOIN users ON items.user_id = users.id
        WHERE 1=1
    """
    params = []

    if keyword:
        query += " AND (items.title LIKE ? OR items.location LIKE ?)"
        params.extend(["%" + keyword + "%", "%" + keyword + "%"])
    if item_type in ["Lost", "Found"]:
        query += " AND items.item_type = ?"
        params.append(item_type)
    if status in ["Active", "Returned"]:
        query += " AND items.status = ?"
        params.append(status)
    query += " ORDER BY items.id DESC"

    conn = get_db_connection()
    found_items = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("admin_items.html", items=found_items)


@admin.route("/admin/item/<int:item_id>/delete", methods=["POST"])
def admin_delete_item(item_id):
    denied = _require_admin()
    if denied:
        return denied

    conn = get_db_connection()
    item = conn.execute(
        "SELECT image FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()

    if item:
        conn.execute("DELETE FROM claims WHERE item_id = ?", (item_id,))
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()

        if item["image"]:
            image_path = os.path.join(
                current_app.config["UPLOAD_FOLDER"],
                item["image"],
            )
            if os.path.exists(image_path):
                os.remove(image_path)
        flash("Item deleted successfully!")
    else:
        flash("Item not found!")

    conn.close()
    return redirect(url_for("admin.admin_items"))


@admin.route("/admin/claims")
def admin_claims():
    denied = _require_admin()
    if denied:
        return denied

    status = request.args.get("status", "")
    query = """
        SELECT claims.*, items.title, users.name
        FROM claims
        LEFT JOIN items ON claims.item_id = items.id
        LEFT JOIN users ON claims.user_id = users.id
        WHERE 1=1
    """
    params = []
    if status in ["Pending", "Approved", "Rejected"]:
        query += " AND claims.status = ?"
        params.append(status)
    query += " ORDER BY claims.id DESC"

    conn = get_db_connection()
    claim_rows = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("admin_claims.html", claims=claim_rows)


@admin.route("/admin/returned")
def admin_returned():
    denied = _require_admin()
    if denied:
        return denied

    conn = get_db_connection()
    found_items = conn.execute("""
        SELECT items.*, users.name
        FROM items
        LEFT JOIN users ON items.user_id = users.id
        WHERE items.status = 'Returned'
        ORDER BY items.id DESC
    """).fetchall()
    conn.close()
    return render_template("admin_returned.html", items=found_items)

