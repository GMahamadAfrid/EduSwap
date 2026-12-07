
import os
import uuid
from datetime import timedelta
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, jsonify
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import URL, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv


# --------------------------------------------------
# LOAD PRIVATE SETTINGS
# --------------------------------------------------

load_dotenv()

app = Flask(__name__)

# --------------------------------------------------
# PROFILE PHOTO UPLOAD SETTINGS
# --------------------------------------------------

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.static_folder, "uploads"
)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


secret_key = os.getenv("SECRET_KEY")

if not secret_key:
    raise RuntimeError("SECRET_KEY is missing from your .env file.")

app.secret_key = secret_key
app.permanent_session_lifetime = timedelta(days=30)


# --------------------------------------------------
# MYSQL CONFIGURATION
# --------------------------------------------------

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


# --------------------------------------------------
# HELPER: VALIDATE PROFILE PHOTO
# --------------------------------------------------

def allowed_image_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_IMAGE_EXTENSIONS
    )


# --------------------------------------------------
# LOGIN PROTECTION
# --------------------------------------------------

def login_required(route_function):

    @wraps(route_function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please sign in to access that page.")
            return redirect(url_for("home"))

        return route_function(*args, **kwargs)

    return wrapper

# --------------------------------------------------
# REACT CONNECTION TEST API
# --------------------------------------------------

@app.route("/api/test")
def api_test():

    return jsonify({
        "success": True,
        "message": "React is successfully connected to Flask!",
        "application": "EduSwap"
    })
# --------------------------------------------------
# PUBLIC HOME PAGE
# --------------------------------------------------

@app.route("/")
def landing_page():
    return render_template("home.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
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
                    login_id_error=(
                        "Account not found. Please sign up to create an account."
                    )
                )

            if not check_password_hash(user["password_hash"], password):
                return render_template(
                    "login.html",
                    entered_login_id=login_id,
                    password_error="Password is incorrect."
                )

            # Award initial 5-credit bonus only once.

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


# --------------------------------------------------
# REGISTRATION
# --------------------------------------------------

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

        # Save user and profile together.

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

                    flash(
                        "This email address or mobile number is already registered."
                    )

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

            flash(
                "That email address or mobile number is already registered."
            )

            return redirect(url_for("register"))

        except SQLAlchemyError:

            app.logger.exception("Registration database error")

            flash(
                "Registration failed because of a database error. Please try again."
            )

            return redirect(url_for("register"))

    return render_template("register.html")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        full_name=session.get("full_name")
    )


# --------------------------------------------------
# HELPER: CLEAN SKILL INPUT
# --------------------------------------------------

def parse_skills(raw_value):

    skill_list = []
    seen = set()

    for item in raw_value.split(","):

        skill = item.strip()

        if not skill:
            continue

        if len(skill) > 100:
            raise ValueError(
                "Each skill must contain no more than 100 characters."
            )

        normalized = skill.casefold()

        if normalized not in seen:
            seen.add(normalized)
            skill_list.append(skill)

    return skill_list


# --------------------------------------------------
# PROFILE: DISPLAY AND SAVE
# --------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    user_id = session["user_id"]

    # SAVE PROFILE

    if request.method == "POST":

        teach_input = request.form.get("teach_skills", "")
        learn_input = request.form.get("learn_skills", "")

        available_days = request.form.get(
            "available_days", ""
        ).strip()

        preferred_time = request.form.get(
            "preferred_time", ""
        ).strip()

        learning_mode = request.form.get(
            "learning_mode", ""
        ).strip()

        # Validate database field lengths.

        if len(available_days) > 255:
            flash(
                "Available days must not exceed 255 characters.",
                "error"
            )
            return redirect(url_for("profile"))

        if len(preferred_time) > 100:
            flash(
                "Preferred time must not exceed 100 characters.",
                "error"
            )
            return redirect(url_for("profile"))

        valid_learning_modes = [
            "",
            "Online",
            "Offline",
            "Both",
            "Both Online and Offline"
        ]

        if learning_mode not in valid_learning_modes:
            flash("Please select a valid learning mode.", "error")
            return redirect(url_for("profile"))

        try:

            teach_skills = parse_skills(teach_input)
            learn_skills = parse_skills(learn_input)

        except ValueError as error:

            flash(str(error), "error")
            return redirect(url_for("profile"))

        # Handle profile photo upload.

        photo_file = request.files.get("profile_photo")
        photo_relative_path = None
        photo_full_path = None

        if photo_file and photo_file.filename:

            if not allowed_image_file(photo_file.filename):
                flash(
                    "Please upload a PNG, JPG, JPEG, GIF, or WEBP image.",
                    "error"
                )
                return redirect(url_for("profile"))

            original_filename = secure_filename(photo_file.filename)

            if not original_filename:
                flash("Invalid image filename.", "error")
                return redirect(url_for("profile"))

            extension = os.path.splitext(original_filename)[1].lower()

            new_filename = (
                f"user_{user_id}_{uuid.uuid4().hex}{extension}"
            )

            photo_full_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                new_filename
            )

            photo_relative_path = f"uploads/{new_filename}"

        # Save all profile changes in one transaction.

        try:

            # Save the image file, if one was selected.

            if photo_full_path:
                photo_file.save(photo_full_path)

            with db.engine.begin() as connection:

                # Check whether profile exists and retrieve old photo path.

                existing_profile = connection.execute(
                    text("""
                        SELECT profile_id, profile_photo
                        FROM profiles
                        WHERE user_id = :user_id
                        FOR UPDATE
                    """),
                    {"user_id": user_id}
                ).first()

                if existing_profile:

                    # Update existing profile.
                    # Preserve the old photo if no new photo was selected.

                    connection.execute(
                        text("""
                            UPDATE profiles
                            SET available_days = :available_days,
                                preferred_time = :preferred_time,
                                learning_mode = :learning_mode,
                                profile_photo = COALESCE(
                                    :profile_photo, profile_photo
                                )
                            WHERE user_id = :user_id
                        """),
                        {
                            "available_days": available_days or None,
                            "preferred_time": preferred_time or None,
                            "learning_mode": learning_mode or None,
                            "profile_photo": photo_relative_path,
                            "user_id": user_id
                        }
                    )

                else:

                    # Create profile if it does not exist.

                    connection.execute(
                        text("""
                            INSERT INTO profiles
                            (
                                user_id,
                                available_days,
                                preferred_time,
                                learning_mode,
                                profile_photo
                            )
                            VALUES
                            (
                                :user_id,
                                :available_days,
                                :preferred_time,
                                :learning_mode,
                                :profile_photo
                            )
                        """),
                        {
                            "user_id": user_id,
                            "available_days": available_days or None,
                            "preferred_time": preferred_time or None,
                            "learning_mode": learning_mode or None,
                            "profile_photo": photo_relative_path
                        }
                    )

                # Delete old skills.

                connection.execute(
                    text("""
                        DELETE FROM skills
                        WHERE user_id = :user_id
                    """),
                    {"user_id": user_id}
                )

                # Insert Teach skills.

                for skill in teach_skills:

                    connection.execute(
                        text("""
                            INSERT INTO skills
                            (user_id, skill_name, skill_type)
                            VALUES
                            (:user_id, :skill_name, 'Teach')
                        """),
                        {
                            "user_id": user_id,
                            "skill_name": skill
                        }
                    )

                # Insert Learn skills.

                for skill in learn_skills:

                    connection.execute(
                        text("""
                            INSERT INTO skills
                            (user_id, skill_name, skill_type)
                            VALUES
                            (:user_id, :skill_name, 'Learn')
                        """),
                        {
                            "user_id": user_id,
                            "skill_name": skill
                        }
                    )

            # Database transaction committed successfully.

            flash(
                "Profile saved successfully!",
                "success"
            )

            return redirect(url_for("profile"))

        except Exception:

            app.logger.exception("Profile saving error")

            # Remove newly uploaded file if saving failed.

            if photo_full_path and os.path.exists(photo_full_path):

                try:
                    os.remove(photo_full_path)
                except OSError:
                    app.logger.exception(
                        "Could not remove failed profile photo upload"
                    )

            flash(
                "Unable to save your profile. Please try again.",
                "error"
            )

            return redirect(url_for("profile"))

    # LOAD PROFILE

    try:

        with db.engine.connect() as connection:

            user = connection.execute(
                text("""
                    SELECT
                        u.user_id,
                        u.full_name,
                        u.email,
                        u.mobile,
                        u.account_type,
                        p.profile_photo,
                        p.student_id,
                        p.college_name,
                        p.department,
                        p.study_year,
                        p.job_title,
                        p.company,
                        p.industry,
                        p.experience_years,
                        p.about_me,
                        p.available_days,
                        p.preferred_time,
                        p.learning_mode
                    FROM users u
                    LEFT JOIN profiles p
                        ON u.user_id = p.user_id
                    WHERE u.user_id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().first()

            if not user:

                flash("Profile not found.", "error")
                return redirect(url_for("dashboard"))

            # Fetch skills.

            skills = connection.execute(
                text("""
                    SELECT
                        skill_id,
                        skill_name,
                        skill_type,
                        skill_level
                    FROM skills
                    WHERE user_id = :user_id
                    ORDER BY skill_id
                """),
                {"user_id": user_id}
            ).mappings().all()

            # Calculate credit balance.

            balance = connection.execute(
                text("""
                    SELECT COALESCE(
                        SUM(
                            CASE
                                WHEN transaction_type IN
                                    ('Bonus', 'Earned', 'Refund')
                                    THEN credits
                                WHEN transaction_type = 'Spent'
                                    THEN -credits
                                ELSE 0
                            END
                        ), 0
                    ) AS balance
                    FROM credit_transactions
                    WHERE user_id = :user_id
                """),
                {"user_id": user_id}
            ).scalar()

            # Fetch credit history.

            transactions = connection.execute(
                text("""
                    SELECT
                        transaction_type,
                        credits,
                        description,
                        created_at
                    FROM credit_transactions
                    WHERE user_id = :user_id
                    ORDER BY created_at DESC, transaction_id DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

        return render_template(
            "profile.html",
            user=user,
            skills=skills,
            balance=balance,
            transactions=transactions
        )

    except SQLAlchemyError:

        app.logger.exception("Error loading profile")

        flash(
            "Unable to load your profile. Please try again.",
            "error"
        )

        return redirect(url_for("dashboard"))


# --------------------------------------------------
# HANDLE FILE TOO LARGE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    flash(
        "Your image is too large. Please choose an image smaller than 2 MB.",
        "error"
    )

    if "user_id" in session:
        return redirect(url_for("profile"))

    return redirect(url_for("home"))


# --------------------------------------------------
# MATCHES
# --------------------------------------------------

@app.route("/matches")
@login_required
def matches():

    return render_template("matches.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()
    flash("You have been signed out.")

    return redirect(url_for("home"))


# --------------------------------------------------
# RUN FLASK APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
