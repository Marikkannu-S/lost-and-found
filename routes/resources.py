from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth import student_required
from database import get_db_connection


resource_bp = Blueprint("resources", __name__)


@resource_bp.route("/resources", methods=["GET", "POST"])
@student_required
def resources():
    conn = get_db_connection()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        condition = request.form.get("resource_condition", "").strip()
        sharing_type = request.form.get("sharing_type", "")
        exchange_want = request.form.get("exchange_want", "").strip()
        if not title or sharing_type not in ["Donation", "Borrow", "Exchange"]:
            conn.close()
            flash("Enter a title and choose a valid sharing type.")
            return redirect(url_for("resources.resources"))

        conn.execute("""
            INSERT INTO resource_listings (
                user_id, title, description, category,
                resource_condition, sharing_type, exchange_want
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            title,
            description,
            category,
            condition,
            sharing_type,
            exchange_want,
        ))
        conn.commit()
        conn.close()
        flash("Resource posted successfully!")
        return redirect(url_for("resources.resources"))

    listings = conn.execute("""
        SELECT r.*, u.name AS owner_name
        FROM resource_listings r
        JOIN users u ON r.user_id=u.id
        WHERE r.status IN ('Available','Requested')
        ORDER BY r.id DESC
    """).fetchall()
    conn.close()
    return render_template("resources.html", listings=listings)


@resource_bp.route("/resource/request/<int:listing_id>", methods=["POST"])
@student_required
def request_resource(listing_id):
    conn = get_db_connection()
    listing = conn.execute(
        "SELECT * FROM resource_listings WHERE id=? AND status='Available'",
        (listing_id,),
    ).fetchone()
    if not listing or listing["user_id"] == session["user_id"]:
        conn.close()
        flash("This resource is not available for your request.")
        return redirect(url_for("resources.resources"))

    exists = conn.execute("""
        SELECT id FROM resource_requests
        WHERE listing_id=? AND requester_id=? AND status='Pending'
    """, (listing_id, session["user_id"])).fetchone()
    if exists:
        conn.close()
        flash("You already have a pending request.")
        return redirect(url_for("resources.resources"))

    conn.execute("""
        INSERT INTO resource_requests (listing_id,requester_id,message)
        VALUES (?,?,?)
    """, (
        listing_id,
        session["user_id"],
        request.form.get("message", "").strip(),
    ))
    conn.execute(
        "UPDATE resource_listings SET status='Requested' WHERE id=?",
        (listing_id,),
    )
    conn.commit()
    conn.close()
    flash("Request sent to the student who posted this resource.")
    return redirect(url_for("resources.resources"))


@resource_bp.route("/my_resources")
@student_required
def my_resources():
    conn = get_db_connection()
    listings = conn.execute(
        "SELECT * FROM resource_listings WHERE user_id=? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    listing_requests = conn.execute("""
        SELECT q.*, r.title, u.name AS requester_name
        FROM resource_requests q
        JOIN resource_listings r ON q.listing_id=r.id
        JOIN users u ON q.requester_id=u.id
        WHERE r.user_id=?
        ORDER BY q.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template(
        "my_resources.html",
        listings=listings,
        requests=listing_requests,
    )


@resource_bp.route(
    "/resource/request/<int:request_id>/<decision>",
    methods=["POST"],
)
@student_required
def decide_resource_request(request_id, decision):
    if decision not in ["Approved", "Rejected", "Completed"]:
        flash("Invalid request action.")
        return redirect(url_for("resources.my_resources"))

    conn = get_db_connection()
    listing_request = conn.execute("""
        SELECT q.*, r.user_id AS owner_id, r.id AS listing_id
        FROM resource_requests q
        JOIN resource_listings r ON q.listing_id=r.id
        WHERE q.id=?
    """, (request_id,)).fetchone()
    if not listing_request or listing_request["owner_id"] != session["user_id"]:
        conn.close()
        flash("Request not found.")
        return redirect(url_for("resources.my_resources"))

    conn.execute(
        "UPDATE resource_requests SET status=? WHERE id=?",
        (decision, request_id),
    )
    if decision == "Approved":
        conn.execute(
            "UPDATE resource_listings SET status='Shared' WHERE id=?",
            (listing_request["listing_id"],),
        )
    elif decision == "Rejected":
        conn.execute(
            "UPDATE resource_listings SET status='Available' WHERE id=?",
            (listing_request["listing_id"],),
        )
    elif decision == "Completed":
        conn.execute(
            "UPDATE resource_listings SET status='Completed' WHERE id=?",
            (listing_request["listing_id"],),
        )

    conn.commit()
    conn.close()
    flash("Resource request updated.")
    return redirect(url_for("resources.my_resources"))

