from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth import student_required
from database import get_db_connection


skill_bp = Blueprint("skills", __name__)


@skill_bp.route("/skills", methods=["GET", "POST"])
@student_required
def skills():
    conn = get_db_connection()
    if request.method == "POST":
        skill = request.form.get("skill_name", "").strip()
        description = request.form.get("description", "").strip()
        mode = request.form.get("mode", "Online")
        if not skill:
            conn.close()
            flash("Enter a skill name.")
            return redirect(url_for("skills.skills"))

        conn.execute("""
            INSERT INTO skill_offers (user_id, skill_name, description, mode)
            VALUES (?, ?, ?, ?)
        """, (
            session["user_id"],
            skill,
            description,
            mode,
        ))
        conn.commit()
        conn.close()
        flash("Your skill offer is now visible to students!")
        return redirect(url_for("skills.skills"))

    offers = conn.execute("""
        SELECT s.*, u.name AS teacher_name
        FROM skill_offers s
        JOIN users u ON s.user_id=u.id
        WHERE s.status='Active'
        ORDER BY s.id DESC
    """).fetchall()
    conn.close()
    return render_template("skills.html", offers=offers)


@skill_bp.route("/skill/request/<int:offer_id>", methods=["POST"])
@student_required
def request_skill(offer_id):
    conn = get_db_connection()
    offer = conn.execute(
        "SELECT * FROM skill_offers WHERE id=? AND status='Active'",
        (offer_id,),
    ).fetchone()
    if not offer or offer["user_id"] == session["user_id"]:
        conn.close()
        flash("You cannot request this skill offer.")
        return redirect(url_for("skills.skills"))

    duplicate = conn.execute("""
        SELECT id FROM skill_requests
        WHERE offer_id=? AND requester_id=? AND status='Pending'
    """, (
        offer_id,
        session["user_id"],
    )).fetchone()
    if duplicate:
        conn.close()
        flash("You already sent a request.")
        return redirect(url_for("skills.skills"))

    conn.execute("""
        INSERT INTO skill_requests (offer_id, requester_id, message)
        VALUES (?, ?, ?)
    """, (
        offer_id,
        session["user_id"],
        request.form.get("message", "").strip(),
    ))
    conn.commit()
    conn.close()
    flash("Learning request sent!")
    return redirect(url_for("skills.skills"))


@skill_bp.route("/my_skills")
@student_required
def my_skills():
    conn = get_db_connection()
    offers = conn.execute(
        "SELECT * FROM skill_offers WHERE user_id=? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    skill_requests = conn.execute("""
        SELECT q.*, s.skill_name, u.name AS learner_name
        FROM skill_requests q
        JOIN skill_offers s ON q.offer_id=s.id
        JOIN users u ON q.requester_id=u.id
        WHERE s.user_id=?
        ORDER BY q.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template(
        "my_skills.html",
        offers=offers,
        requests=skill_requests,
    )


@skill_bp.route(
    "/skill/request/<int:request_id>/<decision>",
    methods=["POST"],
)
@student_required
def decide_skill_request(request_id, decision):
    if decision not in ["Approved", "Rejected"]:
        flash("Invalid action.")
        return redirect(url_for("skills.my_skills"))

    conn = get_db_connection()
    row = conn.execute("""
        SELECT q.id, s.user_id
        FROM skill_requests q
        JOIN skill_offers s ON q.offer_id=s.id
        WHERE q.id=?
    """, (request_id,)).fetchone()
    if not row or row["user_id"] != session["user_id"]:
        conn.close()
        flash("Request not found.")
        return redirect(url_for("skills.my_skills"))

    conn.execute(
        "UPDATE skill_requests SET status=? WHERE id=?",
        (decision, request_id),
    )
    conn.commit()
    conn.close()
    flash("Learning request " + decision.lower() + ".")
    return redirect(url_for("skills.my_skills"))

