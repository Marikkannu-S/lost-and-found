import os
import uuid

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from auth import student_required
from database import get_db_connection


items = Blueprint("items", __name__)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@items.route("/report", methods=["GET", "POST"])
@student_required
def report_item():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        category = request.form["category"]
        item_type = request.form["item_type"]
        location = request.form["location"].strip()

        image = request.files.get("image")
        image_filename = None

        if image and image.filename:
            if not allowed_file(image.filename):
                flash("Only JPG, JPEG and PNG images are allowed!")
                return redirect(url_for("items.report_item"))

            original_filename = secure_filename(image.filename)
            extension = os.path.splitext(original_filename)[1].lower()
            image_filename = uuid.uuid4().hex + extension
            image.save(os.path.join(
                current_app.config["UPLOAD_FOLDER"],
                image_filename,
            ))

        conn = get_db_connection()
        cursor = conn.execute("""
            INSERT INTO items
            (user_id, title, description, category, location, item_type, image)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            title,
            description,
            category,
            location,
            item_type,
            image_filename,
        ))
        new_item_id = cursor.lastrowid
        opposite_type = "Found" if item_type == "Lost" else "Lost"

        matching_items = conn.execute("""
            SELECT id, user_id, title
            FROM items
            WHERE item_type = ?
            AND category = ?
            AND LOWER(TRIM(title)) = LOWER(TRIM(?))
            AND LOWER(TRIM(location)) = LOWER(TRIM(?))
            AND id != ?
            AND status = 'Active'
        """, (
            opposite_type,
            category,
            title,
            location,
            new_item_id,
        )).fetchall()

        for match in matching_items:
            if item_type == "Found":
                notification_user = match["user_id"]
                notification_message = (
                    "Possible match found for your lost item: " + title
                )
            else:
                notification_user = session["user_id"]
                notification_message = (
                    "A possible match has been reported for your lost item: "
                    + title
                )

            conn.execute("""
                INSERT INTO notifications
                (user_id, message, item_id)
                VALUES (?, ?, ?)
            """, (
                notification_user,
                notification_message,
                new_item_id if item_type == "Found" else match["id"],
            ))

        conn.commit()
        conn.close()

        flash("Item reported successfully!")
        if matching_items:
            flash("A possible matching item was found! Notification sent.")

        return redirect(url_for("student.dashboard"))

    return render_template("report_item.html")


@items.route("/search", methods=["GET", "POST"])
@student_required
def search():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    keyword = request.args.get("keyword", "")
    category = request.args.get("category", "").strip()
    location = request.args.get("location", "").strip()
    item_type = request.args.get("item_type", "")
    status = request.args.get("status", "")

    query = """
        SELECT items.*, users.name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE 1=1
    """
    params = []
    if keyword:
        query += " AND (items.title LIKE ? OR items.category LIKE ? OR items.location LIKE ?)"
        params.extend(["%" + keyword + "%", "%" + keyword + "%", "%" + keyword + "%"])
    if category:
        query += " AND LOWER(items.category) LIKE ?"
        params.append("%" + category.lower() + "%")
    if location:
        query += " AND LOWER(items.location) LIKE ?"
        params.append("%" + location.lower() + "%")
    if item_type in ["Lost", "Found"]:
        query += " AND items.item_type = ?"
        params.append(item_type)
    if status in ["Active", "Returned"]:
        query += " AND items.status = ?"
        params.append(status)
    query += " ORDER BY items.created_at DESC"
    found_items = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "search.html",
        items=found_items,
        keyword=keyword,
    )


@items.route("/my_reports")
@student_required
def my_reports():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    found_items = conn.execute("""
        SELECT *
        FROM items
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("my_reports.html", items=found_items)


@items.route("/edit_item/<int:item_id>", methods=["GET", "POST"])
@student_required
def edit_item(item_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    item = conn.execute("""
        SELECT * FROM items
        WHERE id = ? AND user_id = ?
    """, (item_id, session["user_id"])).fetchone()

    if not item:
        conn.close()
        flash("Item not found!")
        return redirect(url_for("items.my_reports"))

    if request.method == "POST":
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        category = request.form["category"].strip()
        location = request.form["location"].strip()

        conn.execute("""
            UPDATE items
            SET title = ?, description = ?, category = ?, location = ?
            WHERE id = ? AND user_id = ?
        """, (
            title,
            description,
            category,
            location,
            item_id,
            session["user_id"],
        ))
        conn.commit()
        conn.close()
        flash("Report updated successfully!")
        return redirect(url_for("items.my_reports"))

    conn.close()
    return render_template("edit_item.html", item=item)


@items.route("/delete_item/<int:item_id>", methods=["POST"])
@student_required
def delete_item(item_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    item = conn.execute("""
        SELECT * FROM items
        WHERE id = ? AND user_id = ?
    """, (item_id, session["user_id"])).fetchone()

    if not item:
        conn.close()
        flash("Item not found!")
        return redirect(url_for("items.my_reports"))

    if item["status"] == "Returned":
        conn.close()
        flash("Returned items cannot be deleted!")
        return redirect(url_for("items.my_reports"))

    if item["image"]:
        image_path = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            item["image"],
        )
        if os.path.exists(image_path):
            os.remove(image_path)

    conn.execute("DELETE FROM claims WHERE item_id = ?", (item_id,))
    conn.execute(
        "DELETE FROM items WHERE id = ? AND user_id = ?",
        (item_id, session["user_id"]),
    )
    conn.commit()
    conn.close()

    flash("Report deleted successfully!")
    return redirect(url_for("items.my_reports"))

