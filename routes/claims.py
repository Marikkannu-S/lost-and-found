from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth import student_required
from database import get_db_connection


claims = Blueprint("claims", __name__)


@claims.route("/claim/<int:item_id>", methods=["GET", "POST"])
@student_required
def claim_item(item_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    item = conn.execute(
        "SELECT * FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()

    if not item:
        conn.close()
        flash("Item not found!")
        return redirect(url_for("items.search"))
    if item["item_type"] != "Found":
        conn.close()
        flash("Only found items can be claimed!")
        return redirect(url_for("items.search"))
    if item["status"] == "Returned":
        conn.close()
        flash("This item has already been returned!")
        return redirect(url_for("items.search"))
    if item["user_id"] == session["user_id"]:
        conn.close()
        flash("You cannot claim your own item!")
        return redirect(url_for("items.search"))

    existing_claim = conn.execute(
        "SELECT id FROM claims WHERE item_id = ? AND user_id = ?",
        (item_id, session["user_id"]),
    ).fetchone()
    if existing_claim:
        conn.close()
        flash("You have already submitted a claim for this item!")
        return redirect(url_for("items.search"))

    if request.method == "POST":
        message = request.form["message"].strip()
        verification_details = request.form.get(
            "verification_details", ""
        ).strip()
        if not message or not verification_details:
            flash(
                "Please enter both your claim explanation "
                "and private ownership details!"
            )
            conn.close()
            return redirect(url_for(
                "claims.claim_item",
                item_id=item_id,
            ))

        conn.execute("""
            INSERT INTO claims (item_id, user_id, message, verification_details)
            VALUES (?, ?, ?, ?)
        """, (
            item_id,
            session["user_id"],
            message,
            verification_details,
        ))
        conn.commit()
        conn.close()
        flash("Claim request submitted successfully!")
        return redirect(url_for("student.dashboard"))

    conn.close()
    return render_template("claim.html", item=item)


@claims.route("/my_claims")
@student_required
def my_claims():
    conn = get_db_connection()
    claim_rows = conn.execute("""
        SELECT claims.*,
               items.title,
               items.category,
               items.location,
               items.status AS item_status
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE claims.user_id = ?
        ORDER BY claims.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("my_claims.html", claims=claim_rows)


@claims.route("/manage_claims")
@student_required
def manage_claims():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    claim_rows = conn.execute("""
        SELECT claims.*,
               items.title,
               items.id AS item_id,
               items.status AS item_status,
               users.name
        FROM claims
        JOIN items ON claims.item_id = items.id
        JOIN users ON claims.user_id = users.id
        WHERE items.user_id = ?
        ORDER BY claims.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("manage_claims.html", claims=claim_rows)


@claims.route("/update_claim/<int:claim_id>/<status>", methods=["POST"])
@student_required
def update_claim(claim_id, status):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    if status not in ["Approved", "Rejected"]:
        flash("Invalid claim status!")
        return redirect(url_for("claims.manage_claims"))

    conn = get_db_connection()
    claim = conn.execute("""
        SELECT claims.id
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE claims.id = ? AND items.user_id = ?
    """, (claim_id, session["user_id"])).fetchone()

    if not claim:
        conn.close()
        flash("Claim request not found!")
        return redirect(url_for("claims.manage_claims"))

    conn.execute(
        "UPDATE claims SET status = ? WHERE id = ?",
        (status, claim_id),
    )
    conn.commit()
    conn.close()
    flash("Claim " + status.lower() + " successfully!")
    return redirect(url_for("claims.manage_claims"))


@claims.route("/mark_returned/<int:item_id>", methods=["POST"])
@student_required
def mark_returned(item_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    approved_claim = conn.execute("""
        SELECT claims.id
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE claims.item_id = ?
        AND items.user_id = ?
        AND claims.status = 'Approved'
    """, (item_id, session["user_id"])).fetchone()

    if not approved_claim:
        conn.close()
        flash("No approved claim found!")
        return redirect(url_for("claims.manage_claims"))

    conn.execute(
        "UPDATE items SET status = 'Returned' WHERE id = ?",
        (item_id,),
    )

    finder = conn.execute(
        "SELECT user_id FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if finder:
        already_awarded = conn.execute("""
            SELECT id FROM rewards
            WHERE user_id = ? AND item_id = ? AND reason = 'Found item returned'
        """, (finder["user_id"], item_id)).fetchone()
        if not already_awarded:
            conn.execute("""
                INSERT INTO rewards (user_id, item_id, points, reason)
                VALUES (?, ?, 50, 'Found item returned')
            """, (finder["user_id"], item_id))
            conn.execute("""
                UPDATE users
                SET points = COALESCE(points, 0) + 50
                WHERE id = ?
            """, (finder["user_id"],))

    conn.commit()
    conn.close()
    flash("Item marked as returned successfully!")
    return redirect(url_for("claims.manage_claims"))

