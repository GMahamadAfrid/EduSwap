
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

from ai_engine.feedback_storage import FeedbackStorage
from ai_engine.recommendations import RecommendationEngine
from ai_engine.explanation_engine import ExplanationEngine
from ai_engine.recommendation_storage import RecommendationStorage

from database import (
    sync_user_to_ai,
    get_all_students_for_ai
)


load_dotenv()

app = Flask(__name__)

secret_key = os.getenv("SECRET_KEY")
if not secret_key:
    raise RuntimeError("SECRET_KEY is missing from your .env file.")

app.secret_key = secret_key
app.permanent_session_lifetime = timedelta(days=30)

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
feedback_storage = FeedbackStorage()


def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access that page.")
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return wrapper


# LOGIN
@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        login_id = request.form.get("login_id", "").strip()
        password = request.form.get("password", "")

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

            if not user:
                return render_template(
                    "login.html",
                    entered_login_id=login_id,
                    login_id_error="Email or mobile number is incorrect."
                )

            if not check_password_hash(user["password_hash"], password):
                return render_template(
                    "login.html",
                    entered_login_id=login_id,
                    password_error="Password is incorrect."
                )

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

            session.clear()
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["email"] = user["email"]
            session["account_type"] = user["account_type"]

            if request.form.get("remember"):
                session.permanent = True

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

        student_id = None
        college = None
        department = None
        year = None

        job_title = None
        company = None
        industry = None
        experience = None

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
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    user_id = session["user_id"]

    feedback_score = {
        "feedback_score": 50.0,
        "total_reviews": 0,
        "average_rating": 0.0
    }

    feedback_history = []
    profile_data = None

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        mobile = request.form.get("mobile", "").strip()

        if not all([full_name, email, mobile]):
            flash("Please enter your name, email and mobile number.")
            return redirect(url_for("profile"))

        student_id = request.form.get("student_id", "").strip()
        college = request.form.get("college", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()

        job_title = request.form.get("job_title", "").strip()
        company = request.form.get("company", "").strip()
        industry = request.form.get("industry", "").strip()
        experience_option = request.form.get("experience", "").strip()

        about = request.form.get("about", "").strip()
        teach_skills = request.form.get("teach_skills", "").strip()
        learn_skills = request.form.get("learn_skills", "").strip()
        available_days = request.form.get("available_days", "").strip()
        preferred_time = request.form.get("preferred_time", "").strip()
        learning_mode = request.form.get("learning_mode", "").strip()

        experience_mapping = {
            "Less than 1 year": 0,
            "1-3 years": 2,
            "4-6 years": 5,
            "7-10 years": 8,
            "More than 10 years": 11
        }

        experience = experience_mapping.get(experience_option)

        try:
            with db.engine.begin() as connection:

                connection.execute(
                    text("""
                        UPDATE users
                        SET full_name = :full_name,
                            email = :email,
                            mobile = :mobile
                        WHERE user_id = :user_id
                    """),
                    {
                        "full_name": full_name,
                        "email": email,
                        "mobile": mobile,
                        "user_id": user_id
                    }
                )

                connection.execute(
                    text("""
                        UPDATE profiles
                        SET
                            student_id = :student_id,
                            college_name = :college,
                            department = :department,
                            study_year = :year,
                            job_title = :job_title,
                            company = :company,
                            industry = :industry,
                            experience_years = :experience,
                            about = :about,
                            teach_skills = :teach_skills,
                            learn_skills = :learn_skills,
                            available_days = :available_days,
                            preferred_time = :preferred_time,
                            learning_mode = :learning_mode
                        WHERE user_id = :user_id
                    """),
                    {
                        "user_id": user_id,
                        "student_id": student_id,
                        "college": college,
                        "department": department,
                        "year": year,
                        "job_title": job_title,
                        "company": company,
                        "industry": industry,
                        "experience": experience,
                        "about": about,
                        "teach_skills": teach_skills,
                        "learn_skills": learn_skills,
                        "available_days": available_days,
                        "preferred_time": preferred_time,
                        "learning_mode": learning_mode
                    }
                )

            # Sync saved profile with AI database
            try:
                sync_user_to_ai(user_id)
            except Exception:
                app.logger.exception("AI profile sync failed")

            session["full_name"] = full_name
            session["email"] = email

            flash("Profile saved successfully!")
            return redirect(url_for("profile"))

        except IntegrityError:
            flash("That email or mobile number is already in use.")
            return redirect(url_for("profile"))

        except SQLAlchemyError:
            app.logger.exception("Profile saving database error")
            flash("Unable to save your profile. Please try again.")
            return redirect(url_for("profile"))

    try:
        with db.engine.connect() as connection:

            profile_data = connection.execute(
                text("""
                    SELECT
                        u.full_name,
                        u.email,
                        u.mobile,
                        u.account_type,
                        p.*
                    FROM users u
                    LEFT JOIN profiles p
                        ON u.user_id = p.user_id
                    WHERE u.user_id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().first()

            ai_student = connection.execute(
                text("""
                    SELECT student_id
                    FROM students
                    WHERE LOWER(email) = LOWER(:email)
                    LIMIT 1
                """),
                {"email": session.get("email")}
            ).mappings().first()

        if ai_student:
            ai_student_id = ai_student["student_id"]
            feedback_score = feedback_storage.get_feedback_score(ai_student_id)
            feedback_history = feedback_storage.get_feedback_history(ai_student_id)

    except Exception:
        app.logger.exception("Profile loading database error")
        flash("Unable to load some profile information.")

    return render_template(
        "profile.html",
        profile_data=profile_data,
        feedback_score=feedback_score,
        feedback_history=feedback_history
    )


# MATCHES - AI RECOMMENDATIONS
@app.route("/matches")
@login_required
def matches():
    try:
        ai_student_id = sync_user_to_ai(session["user_id"])

        students = get_all_students_for_ai()

        target_student = next(
            (s for s in students if s["student_id"] == ai_student_id),
            None
        )

        matches_data = []

        if target_student:
            engine = RecommendationEngine()
            explanation_engine = ExplanationEngine()

            recommendations = engine.generate_recommendations(
                target_student, students
            )

            # Save generated recommendations in MySQL
            storage = RecommendationStorage()
            storage.save_recommendations(
                ai_student_id, recommendations
            )

            for rec in recommendations:
                candidate = next(
                    (
                        s for s in students
                        if s["student_id"] == rec["student_id"]
                    ),
                    {}
                )

                explanation = explanation_engine.explain_recommendation(rec)

                matches_data.append({
                    "id": rec["student_id"],
                    "name": candidate.get("name", "Student"),
                    "avatar": "👤",
                    "type": "Student",
                    "title": "EduSwap Member",
                    "rating": 0,
                    "reviews": rec.get("total_reviews", 0),
                    "compatibility": round(
                        rec.get("compatibility_score", 0)
                    ),
                    "experience": "",
                    "teaches": candidate.get("teach_skills", []),
                    "learns": candidate.get("learn_skills", []),
                    "availability": candidate.get("availability", ""),
                    "mode": candidate.get("preferred_mode", ""),
                    "explanation": explanation["summary"]
                })

        return render_template(
            "matches.html",
            matches_data=matches_data
        )

    except Exception:
        app.logger.exception("AI recommendations failed")
        return render_template(
            "matches.html",
            matches_data=[]
        )


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
