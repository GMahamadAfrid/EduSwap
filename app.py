
import os
from datetime import timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import URL, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv


# Load private settings from .env
load_dotenv()

app = Flask(__name__)

# Flask configuration
secret_key = os.getenv("SECRET_KEY")
if not secret_key:
    raise RuntimeError("SECRET_KEY is missing from your .env file.")

app.secret_key = secret_key
app.permanent_session_lifetime = timedelta(days=30)


# MySQL configuration
required_settings = [
    "DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"
]

missing_settings = [
    setting for setting in required_settings if not os.getenv(setting)
]

if missing_settings:
    raise RuntimeError(
        "Missing database settings in .env: " + ", ".join(missing_settings)
    )

database_url = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Login protection for pages
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access that page.")
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return wrapper


# PUBLIC HOME PAGE
@app.route("/")
def landing_page():
    return render_template("home.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        login_id = request.form.get("login_id", "").strip()
        password = request.form.get("password", "")

        # Check whether both fields are filled
        if not login_id:
            return render_template(
                "login.html",
                entered_login_id=login_id,
                login_id_error="Please enter your email or mobile number."
            )

        if not password:
            return render_template(
                "login.html",
                entered_login_id=login_id,
                password_error="Please enter your password."
            )

        try:
            with db.engine.connect() as connection:
                user = connection.execute(
                    text("""
                        SELECT user_id, full_name, email,
                               password_hash, account_type
                        FROM users
                        WHERE email = :login_id OR mobile = :login_id
                        LIMIT 1
                    """),
                    {"login_id": login_id}
                ).mappings().first()

            # Account does not exist
            if not user:
                return render_template(
                    "login.html",
                    entered_login_id=login_id,
                    login_id_error=(
                        "Account not found. Please sign up to create an account."
                    )
                )

            # Incorrect password
            if not check_password_hash(user["password_hash"], password):
                return render_template(
                    "login.html",
                    entered_login_id=login_id,
                    password_error="Password is incorrect."
                )

            # Give the initial 5-credit bonus only once.
            # Locking the user row prevents simultaneous logins
            # from awarding the bonus twice.
            with db.engine.begin() as connection:

                connection.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE user_id = :user_id
                        FOR UPDATE
                    """),
                    {"user_id": user["user_id"]}
                )

                existing_bonus = connection.execute(
                    text("""
                        SELECT transaction_id
                        FROM credit_transactions
                        WHERE user_id = :user_id
                          AND transaction_type = 'Bonus'
                          AND description = 'Initial login bonus'
                        LIMIT 1
                    """),
                    {"user_id": user["user_id"]}
                ).first()

                if not existing_bonus:
                    connection.execute(
                        text("""
                            INSERT INTO credit_transactions
                            (user_id, transaction_type, credits, description)
                            VALUES
                            (:user_id, 'Bonus', 5.00, 'Initial login bonus')
                        """),
                        {"user_id": user["user_id"]}
                    )

            # Start the user's Flask session
            session.clear()
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["account_type"] = user["account_type"]

            if request.form.get("remember"):
                session.permanent = True

            # Redirect to dashboard after successful login
            return redirect(url_for("dashboard"))

        except SQLAlchemyError:
            app.logger.exception("Login database error")
            return render_template(
                "login.html",
                entered_login_id=login_id,
                database_error="Unable to connect to the database. Please try again."
            )

    return render_template("login.html")


# REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        account_type = request.form.get("account_type", "").lower()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        mobile = request.form.get("mobile", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Validate common fields
        if account_type not in ["student", "professional"]:
            flash("Please select a valid account type.")
            return redirect(url_for("register"))

        if not all([
            full_name, email, mobile, password, confirm_password
        ]):
            flash("Please fill in all common fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        # Default profile values
        student_id = None
        college = None
        department = None
        year = None

        job_title = None
        company = None
        industry = None
        experience = None

        # Student details
        if account_type == "student":

            student_id = request.form.get("student_id", "").strip()
            college = request.form.get("college", "").strip()
            department = request.form.get("department", "").strip()
            year = request.form.get("year", "").strip()

            if not all([student_id, college, department, year]):
                flash("Please complete all student details.")
                return redirect(url_for("register"))

            if year not in ["1", "2", "3", "4", "5"]:
                flash("Please select a valid year of study.")
                return redirect(url_for("register"))

        # Professional details
        else:

            job_title = request.form.get("job_title", "").strip()
            company = request.form.get("company", "").strip()
            industry = request.form.get("industry", "").strip()

            experience_option = request.form.get("experience", "").strip()

            if not all([
                job_title, company, industry, experience_option
            ]):
                flash("Please complete all professional details.")
                return redirect(url_for("register"))

            experience_mapping = {
                "0-1": 0,
                "1-3": 2,
                "3-5": 4,
                "5-10": 7,
                "10+": 10
            }

            if experience_option not in experience_mapping:
                flash("Please select valid work experience.")
                return redirect(url_for("register"))

            experience = experience_mapping[experience_option]

        # Save user and profile in one database transaction
        try:
            with db.engine.begin() as connection:

                existing_user = connection.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE email = :email OR mobile = :mobile
                        LIMIT 1
                    """),
                    {"email": email, "mobile": mobile}
                ).first()

                if existing_user:
                    flash("This email address or mobile number is already registered.")
                    return redirect(url_for("register"))

                password_hash = generate_password_hash(password)

                result = connection.execute(
                    text("""
                        INSERT INTO users
                        (full_name, email, mobile, password_hash, account_type)
                        VALUES
                        (:full_name, :email, :mobile, :password_hash, :account_type)
                    """),
                    {
                        "full_name": full_name,
                        "email": email,
                        "mobile": mobile,
                        "password_hash": password_hash,
                        "account_type": (
                            "Student" if account_type == "student"
                            else "Professional"
                        )
                    }
                )

                new_user_id = result.lastrowid

                connection.execute(
                    text("""
                        INSERT INTO profiles
                        (
                            user_id, student_id, college_name,
                            department, study_year, job_title,
                            company, industry, experience_years
                        )
                        VALUES
                        (
                            :user_id, :student_id, :college,
                            :department, :year, :job_title,
                            :company, :industry, :experience
                        )
                    """),
                    {
                        "user_id": new_user_id,
                        "student_id": student_id,
                        "college": college,
                        "department": department,
                        "year": year,
                        "job_title": job_title,
                        "company": company,
                        "industry": industry,
                        "experience": experience
                    }
                )

            flash("Registration successful! Please sign in.")
            return redirect(url_for("home"))

        except IntegrityError:
            flash("That email address or mobile number is already registered.")
            return redirect(url_for("register"))

        except SQLAlchemyError:
            app.logger.exception("Registration database error")
            flash("Registration failed because of a database error. Please try again.")
            return redirect(url_for("register"))

    return render_template("register.html")


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "dashboard.html",
        full_name=session.get("full_name")
    )


# PROFILE
@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")


# MATCHES
@app.route("/matches")
@login_required
def matches():
    return render_template("matches.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
