import sqlite3
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection


auth = Blueprint("auth", __name__)


def student_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))

        if session.get("role") not in ["student", "admin"]:
            flash("Access denied!")
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


@auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        designation = request.form.get("designation", "").strip()
        department = request.form.get("department", "").strip()
        study_year = request.form.get("study_year", "").strip()
        register_number = request.form.get("register_number", "").strip()
        employee_id = request.form.get("employee_id", "").strip()
        identity_details = request.form.get("identity_details", "").strip()

        if not name or not email or not password or not designation:
            flash("Please fill all required fields!")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters!")
            return redirect(url_for("auth.register"))

        if designation == "Student":
            if not register_number or not department or not study_year:
                flash("Please enter all student details!")
                return redirect(url_for("auth.register"))
        elif designation in ["Teaching Staff", "Non-Teaching Staff", "Lab Assistant"]:
            if not employee_id or not department:
                flash("Please enter your employee ID and department!")
                return redirect(url_for("auth.register"))
        elif designation in ["Watchman / Security", "Office Assistant"]:
            if not identity_details:
                flash("Please enter your duty location or office details!")
                return redirect(url_for("auth.register"))
        elif designation == "Other":
            if not identity_details or not department:
                flash("Please enter your designation and department!")
                return redirect(url_for("auth.register"))
        else:
            flash("Invalid designation selected!")
            return redirect(url_for("auth.register"))

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()
        try:
            conn.execute("""
                INSERT INTO users (
                    name, email, password,
                    designation, department, study_year,
                    register_number, employee_id, identity_details
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name, email, hashed_password,
                designation, department, study_year,
                register_number, employee_id, identity_details
            ))
            conn.commit()
            flash("Registration successful! Please login.")
        except sqlite3.IntegrityError:
            flash("Email already registered!")
        finally:
            conn.close()

        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            if user["account_status"] == "Blocked":
                flash("Your account is blocked. Contact the administrator.")
                return render_template("login.html")

            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["user_name"] = user["name"]

            if user["role"] == "admin":
                return redirect(url_for("admin.admin_dashboard"))
            return redirect(url_for("student.dashboard"))

        flash("Invalid email or password!")

    return render_template("login.html")


@auth.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))

