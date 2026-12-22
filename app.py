
import os
import uuid
from datetime import date, time, timedelta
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

secret_key = os.getenv("SECRET_KEY")

if not secret_key:
    raise RuntimeError("SECRET_KEY is missing from your .env file.")

app.secret_key = secret_key
app.permanent_session_lifetime = timedelta(days=30)


# --------------------------------------------------
# PROFILE PHOTO UPLOAD SETTINGS
# --------------------------------------------------

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.static_folder, "uploads"
)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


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
# HELPER: CREATE NOTIFICATION
# --------------------------------------------------

def create_notification(
    connection,
    user_id,
    title,
    message,
    notification_type
):
    connection.execute(
        text("""
            INSERT INTO notifications
            (
                user_id,
                title,
                message,
                notification_type
            )
            VALUES
            (
                :user_id,
                :title,
                :message,
                :notification_type
            )
        """),
        {
            "user_id": user_id,
            "title": title,
            "message": message,
            "notification_type": notification_type
        }
    )

# ==========================================
# NOTIFICATION API ROUTES
# ==========================================

@app.route("/api/notifications", methods=["GET"])
@login_required
def get_notifications():
    try:
        user_id = session["user_id"]

        with db.engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        notification_id,
                        title,
                        message,
                        notification_type,
                        is_read,
                        created_at
                    FROM notifications
                    WHERE user_id = :user_id
                    ORDER BY created_at DESC, notification_id DESC
                    LIMIT 50
                """),
                {"user_id": user_id}
            )

            notifications = []

            for row in result.mappings():
                notification = dict(row)

                if notification.get("created_at"):
                    notification["created_at"] = (
                        notification["created_at"].isoformat()
                    )

                notification["is_read"] = bool(notification["is_read"])
                notifications.append(notification)

        return jsonify({
            "success": True,
            "notifications": notifications
        }), 200

    except SQLAlchemyError:
        app.logger.exception("Error fetching notifications")
        return jsonify({
            "success": False,
            "message": "Unable to fetch notifications."
        }), 500


@app.route("/api/notifications/unread-count", methods=["GET"])
@login_required
def get_unread_notification_count():
    try:
        user_id = session["user_id"]

        with db.engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT COUNT(*) AS unread_count
                    FROM notifications
                    WHERE user_id = :user_id
                    AND is_read = 0
                """),
                {"user_id": user_id}
            )

            unread_count = result.scalar() or 0

        return jsonify({
            "success": True,
            "unread_count": unread_count
        }), 200

    except SQLAlchemyError:
        app.logger.exception("Error counting unread notifications")
        return jsonify({
            "success": False,
            "message": "Unable to count unread notifications."
        }), 500


@app.route(
    "/api/notifications/<int:notification_id>/read",
    methods=["POST"]
)
@login_required
def mark_notification_as_read(notification_id):
    try:
        user_id = session["user_id"]

        with db.engine.begin() as connection:
            result = connection.execute(
                text("""
                    UPDATE notifications
                    SET is_read = 1
                    WHERE notification_id = :notification_id
                    AND user_id = :user_id
                """),
                {
                    "notification_id": notification_id,
                    "user_id": user_id
                }
            )

            if result.rowcount == 0:
                return jsonify({
                    "success": False,
                    "message": "Notification not found."
                }), 404

        return jsonify({
            "success": True,
            "message": "Notification marked as read."
        }), 200

    except SQLAlchemyError:
        app.logger.exception("Error marking notification as read")
        return jsonify({
            "success": False,
            "message": "Unable to update notification."
        }), 500


@app.route("/api/notifications/read-all", methods=["POST"])
@login_required
def mark_all_notifications_as_read():
    try:
        user_id = session["user_id"]

        with db.engine.begin() as connection:
            result = connection.execute(
                text("""
                    UPDATE notifications
                    SET is_read = 1
                    WHERE user_id = :user_id
                    AND is_read = 0
                """),
                {"user_id": user_id}
            )

            updated_count = result.rowcount

        return jsonify({
            "success": True,
            "message": "All notifications marked as read.",
            "updated_count": updated_count
        }), 200

    except SQLAlchemyError:
        app.logger.exception("Error marking all notifications as read")
        return jsonify({
            "success": False,
            "message": "Unable to update notifications."
        }), 500



# --------------------------------------------------
# HELPER: GET CREDIT BALANCE
# --------------------------------------------------

def get_credit_balance(connection, user_id):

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

    return float(balance or 0)


# --------------------------------------------------
# HELPER: GET RESERVED CREDITS
# --------------------------------------------------

def get_reserved_credits(connection, user_id):

    reserved = connection.execute(
        text("""
            SELECT COALESCE(SUM(duration_minutes >= 60), 0)
            FROM sessions
            WHERE learner_id = :user_id
              AND session_status = 'Scheduled'
              AND duration_minutes >= 60
        """),
        {"user_id": user_id}
    ).scalar()

    return int(reserved or 0)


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

        try:

            if photo_full_path:
                photo_file.save(photo_full_path)

            with db.engine.begin() as connection:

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

                connection.execute(
                    text("""
                        DELETE FROM skills
                        WHERE user_id = :user_id
                    """),
                    {"user_id": user_id}
                )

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

            flash("Profile saved successfully!", "success")
            return redirect(url_for("profile"))

        except Exception:

            app.logger.exception("Profile saving error")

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

            balance = get_credit_balance(connection, user_id)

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
# MATCHES PAGE
# --------------------------------------------------

@app.route("/matches")
@login_required
def matches():

    return render_template("matches.html")


# --------------------------------------------------
# API: RULE-BASED SKILL MATCHING AND SEARCH
# --------------------------------------------------

@app.route("/api/matches")
@login_required
def search_matches():

    user_id = session["user_id"]

    search = request.args.get("q", "").strip()[:100]
    skill = request.args.get("skill", "").strip()[:100]
    account_type = request.args.get("type", "").strip()
    availability = request.args.get("availability", "").strip()[:100]
    learning_mode = request.args.get("mode", "").strip()

    if account_type not in ["", "Student", "Professional"]:
        return jsonify({
            "success": False,
            "message": "Invalid account type."
        }), 400

    if learning_mode not in [
        "", "Online", "Offline", "Both", "Both Online and Offline"
    ]:
        return jsonify({
            "success": False,
            "message": "Invalid learning mode."
        }), 400

    try:

        with db.engine.connect() as connection:

            my_skills = connection.execute(
                text("""
                    SELECT skill_name, skill_type
                    FROM skills
                    WHERE user_id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().all()

            my_teach = {
                row["skill_name"].strip().casefold()
                for row in my_skills
                if row["skill_type"] == "Teach"
            }

            my_learn = {
                row["skill_name"].strip().casefold()
                for row in my_skills
                if row["skill_type"] == "Learn"
            }

            results = connection.execute(
                text("""
                    SELECT
                        u.user_id,
                        u.full_name,
                        u.account_type,
                        p.profile_photo,
                        p.college_name,
                        p.job_title,
                        p.available_days,
                        p.preferred_time,
                        p.learning_mode,
                        s.skill_name,
                        s.skill_type,
                        s.skill_level,
                        s.description

                    FROM users u

                    LEFT JOIN profiles p
                        ON u.user_id = p.user_id

                    LEFT JOIN skills s
                        ON u.user_id = s.user_id

                    WHERE u.user_id != :user_id

                    AND (
                        :account_type = ''
                        OR u.account_type = :account_type
                    )

                    AND (
                        :availability = ''
                        OR LOWER(
                            CONCAT(
                                COALESCE(p.available_days, ''),
                                ' ',
                                COALESCE(p.preferred_time, '')
                            )
                        ) LIKE :availability_pattern
                    )

                    AND (
                        :learning_mode = ''
                        OR p.learning_mode = :learning_mode
                        OR p.learning_mode IN (
                            'Both',
                            'Both Online and Offline'
                        )
                    )

                    AND (
                        :skill = ''
                        OR EXISTS (
                            SELECT 1
                            FROM skills teach_skill
                            WHERE teach_skill.user_id = u.user_id
                            AND teach_skill.skill_type = 'Teach'
                            AND LOWER(teach_skill.skill_name)
                                LIKE :skill_pattern
                        )
                    )

                    AND (
                        :search = ''
                        OR LOWER(u.full_name) LIKE :search_pattern
                        OR EXISTS (
                            SELECT 1
                            FROM skills search_skill
                            WHERE search_skill.user_id = u.user_id
                            AND LOWER(search_skill.skill_name)
                                LIKE :search_pattern
                        )
                    )

                    ORDER BY u.full_name, s.skill_type, s.skill_name
                """),
                {
                    "user_id": user_id,
                    "account_type": account_type,
                    "availability": availability,
                    "availability_pattern": f"%{availability.casefold()}%",
                    "learning_mode": learning_mode,
                    "skill": skill,
                    "skill_pattern": f"%{skill.casefold()}%",
                    "search": search,
                    "search_pattern": f"%{search.casefold()}%"
                }
            ).mappings().all()

        people = {}

        for row in results:

            person_id = row["user_id"]

            if person_id not in people:

                title = (
                    row["job_title"]
                    or row["college_name"]
                    or row["account_type"]
                )

                people[person_id] = {
                    "id": person_id,
                    "name": row["full_name"],
                    "type": row["account_type"],
                    "title": title,
                    "profile_photo": row["profile_photo"],
                    "availability": row["available_days"] or "",
                    "preferred_time": row["preferred_time"] or "",
                    "mode": row["learning_mode"] or "Not specified",
                    "teaches": [],
                    "learns": []
                }

            if row["skill_name"]:

                skill_info = {
                    "name": row["skill_name"],
                    "level": row["skill_level"] or "Not specified",
                    "description": row["description"] or ""
                }

                if row["skill_type"] == "Teach":
                    people[person_id]["teaches"].append(skill_info)

                elif row["skill_type"] == "Learn":
                    people[person_id]["learns"].append(skill_info)

        matched_people = []

        for person in people.values():

            their_teach = {
                item["name"].strip().casefold()
                for item in person["teaches"]
            }

            their_learn = {
                item["name"].strip().casefold()
                for item in person["learns"]
            }

            they_can_teach = my_learn.intersection(their_teach)
            you_can_teach = my_teach.intersection(their_learn)

            if not they_can_teach and not you_can_teach:
                continue

            if they_can_teach and you_can_teach:

                match_type = "Two-way match"
                match_priority = 2

            else:

                match_type = "One-way match"
                match_priority = 1

            person["match_type"] = match_type

            person["they_can_teach_you"] = sorted(they_can_teach)
            person["you_can_teach_them"] = sorted(you_can_teach)

            person["match_skill_count"] = (
                len(they_can_teach) + len(you_can_teach)
            )

            person["explanation"] = (
                "You can exchange skills in both directions."
                if match_priority == 2
                else "There is a potential one-way skill exchange."
            )

            person["_match_priority"] = match_priority

            matched_people.append(person)

        matched_people.sort(
            key=lambda person: (
                -person["_match_priority"],
                -person["match_skill_count"],
                person["name"].casefold()
            )
        )

        for person in matched_people:
            person.pop("_match_priority", None)

        return jsonify({
            "success": True,
            "count": len(matched_people),
            "matches": matched_people
        })

    except SQLAlchemyError:

        app.logger.exception("Rule-based matching database error")

        return jsonify({
            "success": False,
            "message": "Unable to find skill matches right now."
        }), 500


# --------------------------------------------------
# API: GET INCOMING, OUTGOING AND ACCEPTED REQUESTS
# --------------------------------------------------

@app.route("/api/requests", methods=["GET"])
@login_required
def get_exchange_requests():

    user_id = session["user_id"]

    try:

        with db.engine.connect() as connection:

            incoming = connection.execute(
                text("""
                    SELECT
                        er.request_id,
                        er.sender_id,
                        er.receiver_id,
                        sender.full_name AS sender_name,
                        receiver.full_name AS receiver_name,
                        er.skill_offered,
                        er.skill_requested,
                        er.message,
                        er.status,
                        er.created_at
                    FROM exchange_requests er
                    JOIN users sender
                        ON sender.user_id = er.sender_id
                    JOIN users receiver
                        ON receiver.user_id = er.receiver_id
                    WHERE er.receiver_id = :user_id
                      AND er.status = 'Pending'
                    ORDER BY er.created_at DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

            outgoing = connection.execute(
                text("""
                    SELECT
                        er.request_id,
                        er.sender_id,
                        er.receiver_id,
                        sender.full_name AS sender_name,
                        receiver.full_name AS receiver_name,
                        er.skill_offered,
                        er.skill_requested,
                        er.message,
                        er.status,
                        er.created_at
                    FROM exchange_requests er
                    JOIN users sender
                        ON sender.user_id = er.sender_id
                    JOIN users receiver
                        ON receiver.user_id = er.receiver_id
                    WHERE er.sender_id = :user_id
                    ORDER BY er.created_at DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

            accepted = connection.execute(
                text("""
                    SELECT
                        er.request_id,
                        er.sender_id,
                        er.receiver_id,
                        sender.full_name AS sender_name,
                        receiver.full_name AS receiver_name,
                        er.skill_offered,
                        er.skill_requested,
                        er.message,
                        er.status,
                        er.created_at
                    FROM exchange_requests er
                    JOIN users sender
                        ON sender.user_id = er.sender_id
                    JOIN users receiver
                        ON receiver.user_id = er.receiver_id
                    WHERE (
                        er.sender_id = :user_id
                        OR er.receiver_id = :user_id
                    )
                    AND er.status = 'Accepted'
                    ORDER BY er.created_at DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

        def serialize_requests(rows):
            serialized = []

            for row in rows:
                item = dict(row)

                if item.get("created_at"):
                    item["created_at"] = item["created_at"].isoformat()

                serialized.append(item)

            return serialized

        return jsonify({
            "success": True,
            "incoming": serialize_requests(incoming),
            "outgoing": serialize_requests(outgoing),
            "accepted": serialize_requests(accepted)
        })

    except SQLAlchemyError:

        app.logger.exception("Error loading exchange requests")

        return jsonify({
            "success": False,
            "message": "Unable to load exchange requests."
        }), 500


# --------------------------------------------------
# API: SEND EXCHANGE REQUEST
# --------------------------------------------------

@app.route("/api/requests", methods=["POST"])
@login_required
def send_exchange_request():

    sender_id = session["user_id"]

    data = request.get_json(silent=True) or {}

    receiver_id = data.get("receiver_id")
    skill_offered = str(data.get("skill_offered", "")).strip()
    skill_requested = str(data.get("skill_requested", "")).strip()
    message = str(data.get("message", "")).strip()

    if not receiver_id:
        return jsonify({
            "success": False,
            "message": "Please select a user to send the request to."
        }), 400

    try:
        receiver_id = int(receiver_id)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Invalid receiver ID."
        }), 400

    if sender_id == receiver_id:
        return jsonify({
            "success": False,
            "message": "You cannot send an exchange request to yourself."
        }), 400

    if not skill_offered or not skill_requested:
        return jsonify({
            "success": False,
            "message": "Please provide both offered and requested skills."
        }), 400

    if len(skill_offered) > 100 or len(skill_requested) > 100:
        return jsonify({
            "success": False,
            "message": "Skill names cannot exceed 100 characters."
        }), 400

    if len(message) > 5000:
        return jsonify({
            "success": False,
            "message": "The request message is too long."
        }), 400

    try:

        with db.engine.begin() as connection:

            receiver = connection.execute(
                text("""
                    SELECT user_id, full_name
                    FROM users
                    WHERE user_id = :receiver_id
                    FOR UPDATE
                """),
                {"receiver_id": receiver_id}
            ).mappings().first()

            if not receiver:
                return jsonify({
                    "success": False,
                    "message": "The selected user does not exist."
                }), 404

            sender_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :sender_id
                      AND skill_type = 'Teach'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_offered))
                    LIMIT 1
                """),
                {
                    "sender_id": sender_id,
                    "skill_offered": skill_offered
                }
            ).first()

            sender_learning_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :sender_id
                      AND skill_type = 'Learn'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_requested))
                    LIMIT 1
                """),
                {
                    "sender_id": sender_id,
                    "skill_requested": skill_requested
                }
            ).first()

            receiver_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :receiver_id
                      AND skill_type = 'Teach'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_requested))
                    LIMIT 1
                """),
                {
                    "receiver_id": receiver_id,
                    "skill_requested": skill_requested
                }
            ).first()

            receiver_learning_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :receiver_id
                      AND skill_type = 'Learn'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_offered))
                    LIMIT 1
                """),
                {
                    "receiver_id": receiver_id,
                    "skill_offered": skill_offered
                }
            ).first()

            if not sender_skill or not sender_learning_skill:
                return jsonify({
                    "success": False,
                    "message": (
                        "Your offered skill must be in your Teach skills, "
                        "and your requested skill must be in your Learn skills."
                    )
                }), 400

            if not receiver_skill or not receiver_learning_skill:
                return jsonify({
                    "success": False,
                    "message": (
                        "The selected user's skills do not support this exchange."
                    )
                }), 400

            duplicate = connection.execute(
                text("""
                    SELECT request_id
                    FROM exchange_requests
                    WHERE sender_id = :sender_id
                      AND receiver_id = :receiver_id
                      AND LOWER(skill_offered) = LOWER(:skill_offered)
                      AND LOWER(skill_requested) = LOWER(:skill_requested)
                      AND status = 'Pending'
                    LIMIT 1
                """),
                {
                    "sender_id": sender_id,
                    "receiver_id": receiver_id,
                    "skill_offered": skill_offered,
                    "skill_requested": skill_requested
                }
            ).first()

            if duplicate:
                return jsonify({
                    "success": False,
                    "message": "You already have a pending request for this exchange."
                }), 409

            result = connection.execute(
                text("""
                    INSERT INTO exchange_requests
                    (
                        sender_id,
                        receiver_id,
                        skill_offered,
                        skill_requested,
                        message,
                        status
                    )
                    VALUES
                    (
                        :sender_id,
                        :receiver_id,
                        :skill_offered,
                        :skill_requested,
                        :message,
                        'Pending'
                    )
                """),
                {
                    "sender_id": sender_id,
                    "receiver_id": receiver_id,
                    "skill_offered": skill_offered,
                    "skill_requested": skill_requested,
                    "message": message or None
                }
            )

            request_id = result.lastrowid

            create_notification(
                connection,
                receiver_id,
                "New Exchange Request",
                (
                    f"{session.get('full_name', 'A user')} sent you an "
                    f"exchange request offering {skill_offered} "
                    f"and requesting {skill_requested}."
                ),
                "Exchange Request"
            )

        return jsonify({
            "success": True,
            "message": "Exchange request sent successfully.",
            "request_id": request_id
        }), 201

    except SQLAlchemyError:

        app.logger.exception("Error sending exchange request")

        return jsonify({
            "success": False,
            "message": "Unable to send the exchange request."
        }), 500


# --------------------------------------------------
# API: ACCEPT EXCHANGE REQUEST
# --------------------------------------------------

@app.route(
    "/api/requests/<int:request_id>/accept",
    methods=["POST"]
)
@login_required
def accept_exchange_request(request_id):

    user_id = session["user_id"]

    try:

        with db.engine.begin() as connection:

            exchange_request = connection.execute(
                text("""
                    SELECT
                        request_id,
                        sender_id,
                        receiver_id,
                        skill_offered,
                        skill_requested,
                        status
                    FROM exchange_requests
                    WHERE request_id = :request_id
                    FOR UPDATE
                """),
                {"request_id": request_id}
            ).mappings().first()

            if not exchange_request:
                return jsonify({
                    "success": False,
                    "message": "Exchange request not found."
                }), 404

            if exchange_request["receiver_id"] != user_id:
                return jsonify({
                    "success": False,
                    "message": "You are not allowed to accept this request."
                }), 403

            if exchange_request["status"] != "Pending":
                return jsonify({
                    "success": False,
                    "message": "This request is no longer pending."
                }), 409

            connection.execute(
                text("""
                    UPDATE exchange_requests
                    SET status = 'Accepted'
                    WHERE request_id = :request_id
                """),
                {"request_id": request_id}
            )

            create_notification(
                connection,
                exchange_request["sender_id"],
                "Exchange Request Accepted",
                (
                    f"{session.get('full_name', 'The user')} accepted your "
                    f"exchange request for {exchange_request['skill_offered']} "
                    f"and {exchange_request['skill_requested']}."
                ),
                "Request Accepted"
            )

        return jsonify({
            "success": True,
            "message": "Exchange request accepted successfully."
        })

    except SQLAlchemyError:

        app.logger.exception("Error accepting exchange request")

        return jsonify({
            "success": False,
            "message": "Unable to accept the exchange request."
        }), 500


# --------------------------------------------------
# API: REJECT EXCHANGE REQUEST
# --------------------------------------------------

@app.route(
    "/api/requests/<int:request_id>/reject",
    methods=["POST"]
)
@login_required
def reject_exchange_request(request_id):

    user_id = session["user_id"]

    try:

        with db.engine.begin() as connection:

            exchange_request = connection.execute(
                text("""
                    SELECT
                        request_id,
                        sender_id,
                        receiver_id,
                        skill_offered,
                        skill_requested,
                        status
                    FROM exchange_requests
                    WHERE request_id = :request_id
                    FOR UPDATE
                """),
                {"request_id": request_id}
            ).mappings().first()

            if not exchange_request:
                return jsonify({
                    "success": False,
                    "message": "Exchange request not found."
                }), 404

            if exchange_request["receiver_id"] != user_id:
                return jsonify({
                    "success": False,
                    "message": "You are not allowed to reject this request."
                }), 403

            if exchange_request["status"] != "Pending":
                return jsonify({
                    "success": False,
                    "message": "This request is no longer pending."
                }), 409

            connection.execute(
                text("""
                    UPDATE exchange_requests
                    SET status = 'Rejected'
                    WHERE request_id = :request_id
                """),
                {"request_id": request_id}
            )

            create_notification(
                connection,
                exchange_request["sender_id"],
                "Exchange Request Rejected",
                (
                    f"{session.get('full_name', 'The user')} rejected your "
                    f"exchange request for {exchange_request['skill_offered']} "
                    f"and {exchange_request['skill_requested']}."
                ),
                "Request Rejected"
            )

        return jsonify({
            "success": True,
            "message": "Exchange request rejected."
        })

    except SQLAlchemyError:

        app.logger.exception("Error rejecting exchange request")

        return jsonify({
            "success": False,
            "message": "Unable to reject the exchange request."
        }), 500


# --------------------------------------------------
# API: CANCEL OUTGOING EXCHANGE REQUEST
# --------------------------------------------------

@app.route(
    "/api/requests/<int:request_id>/cancel",
    methods=["POST"]
)
@login_required
def cancel_exchange_request(request_id):

    user_id = session["user_id"]

    try:

        with db.engine.begin() as connection:

            exchange_request = connection.execute(
                text("""
                    SELECT
                        request_id,
                        sender_id,
                        receiver_id,
                        skill_offered,
                        skill_requested,
                        status
                    FROM exchange_requests
                    WHERE request_id = :request_id
                    FOR UPDATE
                """),
                {"request_id": request_id}
            ).mappings().first()

            if not exchange_request:
                return jsonify({
                    "success": False,
                    "message": "Exchange request not found."
                }), 404

            if exchange_request["sender_id"] != user_id:
                return jsonify({
                    "success": False,
                    "message": "You are not allowed to cancel this request."
                }), 403

            if exchange_request["status"] != "Pending":
                return jsonify({
                    "success": False,
                    "message": "Only pending requests can be cancelled."
                }), 409

            connection.execute(
                text("""
                    UPDATE exchange_requests
                    SET status = 'Cancelled'
                    WHERE request_id = :request_id
                """),
                {"request_id": request_id}
            )

            create_notification(
                connection,
                exchange_request["receiver_id"],
                "Exchange Request Cancelled",
                (
                    f"{session.get('full_name', 'The user')} cancelled "
                    f"their exchange request for "
                    f"{exchange_request['skill_offered']} and "
                    f"{exchange_request['skill_requested']}."
                ),
                "Request Cancelled"
            )

        return jsonify({
            "success": True,
            "message": "Exchange request cancelled successfully."
        })

    except SQLAlchemyError:

        app.logger.exception("Error cancelling exchange request")

        return jsonify({
            "success": False,
            "message": "Unable to cancel the exchange request."
        }), 500


# --------------------------------------------------
# API: GET SCHEDULED SESSIONS
# --------------------------------------------------

@app.route("/api/sessions", methods=["GET"])
@login_required
def get_sessions():

    user_id = session["user_id"]

    try:

        with db.engine.connect() as connection:

            sessions = connection.execute(
                text("""
                    SELECT
                        s.session_id,
                        s.request_id,
                        s.teacher_id,
                        s.learner_id,
                        teacher.full_name AS teacher_name,
                        learner.full_name AS learner_name,

                        CASE
                            WHEN s.teacher_id = er.sender_id
                                THEN er.skill_offered
                            ELSE er.skill_requested
                        END AS skill_taught,

                        s.session_date,
                        s.start_time,
                        s.duration_minutes,
                        s.session_mode,
                        s.session_status,
                        s.teacher_confirmed,
                        s.learner_confirmed,
                        s.credits_transferred,
                        s.created_at

                    FROM sessions s

                    JOIN users teacher
                        ON teacher.user_id = s.teacher_id

                    JOIN users learner
                        ON learner.user_id = s.learner_id

                    JOIN exchange_requests er
                        ON er.request_id = s.request_id

                    WHERE s.teacher_id = :user_id
                       OR s.learner_id = :user_id

                    ORDER BY
                        s.session_date DESC,
                        s.start_time DESC,
                        s.session_id DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

        serialized_sessions = []

        for item in sessions:

            session_item = dict(item)

            for field in ["session_date", "start_time", "created_at"]:

                if session_item.get(field):
                    session_item[field] = session_item[field].isoformat()

            serialized_sessions.append(session_item)

        return jsonify({
            "success": True,
            "count": len(serialized_sessions),
            "sessions": serialized_sessions
        })

    except SQLAlchemyError:

        app.logger.exception("Error loading sessions")

        return jsonify({
            "success": False,
            "message": "Unable to load your sessions."
        }), 500


# --------------------------------------------------
# API: SCHEDULE A SESSION
# --------------------------------------------------

@app.route("/api/sessions", methods=["POST"])
@login_required
def schedule_session():

    current_user_id = session["user_id"]

    data = request.get_json(silent=True) or {}

    request_id = data.get("request_id")
    teacher_id = data.get("teacher_id")
    session_date_input = str(data.get("session_date", "")).strip()
    start_time_input = str(data.get("start_time", "")).strip()
    duration_input = data.get("duration_minutes")
    session_mode = str(data.get("session_mode", "")).strip()

    try:
        request_id = int(request_id)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please provide a valid exchange request ID."
        }), 400

    try:
        teacher_id = int(teacher_id)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please select a valid teacher."
        }), 400

    try:
        scheduled_date = date.fromisoformat(session_date_input)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please provide a valid session date in YYYY-MM-DD format."
        }), 400

    if scheduled_date < date.today():
        return jsonify({
            "success": False,
            "message": "A session cannot be scheduled for a past date."
        }), 400

    try:
        scheduled_time = time.fromisoformat(start_time_input)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please provide a valid session start time."
        }), 400

    try:
        duration_minutes = int(duration_input)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please provide a valid session duration."
        }), 400

    if duration_minutes < 15 or duration_minutes > 240:
        return jsonify({
            "success": False,
            "message": "Session duration must be between 15 and 240 minutes."
        }), 400

    if session_mode not in ["Online", "Offline"]:
        return jsonify({
            "success": False,
            "message": "Session mode must be Online or Offline."
        }), 400

    try:

        with db.engine.begin() as connection:

            exchange_request = connection.execute(
                text("""
                    SELECT
                        request_id,
                        sender_id,
                        receiver_id,
                        skill_offered,
                        skill_requested,
                        status
                    FROM exchange_requests
                    WHERE request_id = :request_id
                    FOR UPDATE
                """),
                {"request_id": request_id}
            ).mappings().first()

            if not exchange_request:
                return jsonify({
                    "success": False,
                    "message": "Exchange request not found."
                }), 404

            if exchange_request["status"] != "Accepted":
                return jsonify({
                    "success": False,
                    "message": "Only accepted exchange requests can be scheduled."
                }), 409

            sender_id = exchange_request["sender_id"]
            receiver_id = exchange_request["receiver_id"]

            if current_user_id not in [sender_id, receiver_id]:
                return jsonify({
                    "success": False,
                    "message": "You are not a participant in this exchange."
                }), 403

            if teacher_id == sender_id:

                learner_id = receiver_id
                skill_taught = exchange_request["skill_offered"]

            elif teacher_id == receiver_id:

                learner_id = sender_id
                skill_taught = exchange_request["skill_requested"]

            else:

                return jsonify({
                    "success": False,
                    "message": "The selected teacher must be one of the exchange participants."
                }), 400

            # A user with zero credits may still teach.
            # However, they cannot be scheduled as the learner.

            connection.execute(
                text("""
                    SELECT user_id
                    FROM users
                    WHERE user_id = :learner_id
                    FOR UPDATE
                """),
                {"learner_id": learner_id}
            ).first()

            learner_balance = get_credit_balance(
                connection,
                learner_id
            )

            reserved_credits = get_reserved_credits(
                connection,
                learner_id
            )

            available_credits = learner_balance - reserved_credits

            if available_credits < 1:
                return jsonify({
                    "success": False,
                    "message": (
                        "You need at least 1 available credit to schedule "
                        "a learning session. Your balance is zero or your "
                        "available credit is already reserved for another "
                        "scheduled session. You can still teach other users "
                        "to earn credits."
                    ),
                    "credit_balance": learner_balance,
                    "reserved_credits": reserved_credits
                }), 403

            teacher_has_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :teacher_id
                      AND skill_type = 'Teach'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_name))
                    LIMIT 1
                """),
                {
                    "teacher_id": teacher_id,
                    "skill_name": skill_taught
                }
            ).first()

            learner_has_skill = connection.execute(
                text("""
                    SELECT skill_id
                    FROM skills
                    WHERE user_id = :learner_id
                      AND skill_type = 'Learn'
                      AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_name))
                    LIMIT 1
                """),
                {
                    "learner_id": learner_id,
                    "skill_name": skill_taught
                }
            ).first()

            if not teacher_has_skill or not learner_has_skill:
                return jsonify({
                    "success": False,
                    "message": (
                        "The selected teaching direction is no longer "
                        "supported by the participants' current skills."
                    )
                }), 409

            existing_session = connection.execute(
                text("""
                    SELECT session_id, session_status
                    FROM sessions
                    WHERE request_id = :request_id
                      AND teacher_id = :teacher_id
                      AND learner_id = :learner_id
                      AND session_status != 'Cancelled'
                    LIMIT 1
                """),
                {
                    "request_id": request_id,
                    "teacher_id": teacher_id,
                    "learner_id": learner_id
                }
            ).mappings().first()

            if existing_session:
                return jsonify({
                    "success": False,
                    "message": (
                        "A session for this teaching direction already exists."
                    ),
                    "session_id": existing_session["session_id"],
                    "session_status": existing_session["session_status"]
                }), 409

            result = connection.execute(
                text("""
                    INSERT INTO sessions
                    (
                        request_id,
                        teacher_id,
                        learner_id,
                        session_date,
                        start_time,
                        duration_minutes,
                        session_mode,
                        session_status,
                        teacher_confirmed,
                        learner_confirmed,
                        credits_transferred
                    )
                    VALUES
                    (
                        :request_id,
                        :teacher_id,
                        :learner_id,
                        :session_date,
                        :start_time,
                        :duration_minutes,
                        :session_mode,
                        'Scheduled',
                        0,
                        0,
                        0.00
                    )
                """),
                {
                    "request_id": request_id,
                    "teacher_id": teacher_id,
                    "learner_id": learner_id,
                    "session_date": scheduled_date,
                    "start_time": scheduled_time,
                    "duration_minutes": duration_minutes,
                    "session_mode": session_mode
                }
            )

            new_session_id = result.lastrowid

            other_user_id = (
                learner_id
                if current_user_id == teacher_id
                else teacher_id
            )

            create_notification(
                connection,
                other_user_id,
                "New Session Scheduled",
                (
                    f"{session.get('full_name', 'Your exchange partner')} "
                    f"scheduled a {session_mode.lower()} session for "
                    f"{skill_taught} on {scheduled_date.isoformat()} "
                    f"at {scheduled_time.strftime('%H:%M')}."
                ),
                "Session Scheduled"
            )

        return jsonify({
            "success": True,
            "message": "Session scheduled successfully.",
            "session_id": new_session_id,
            "request_id": request_id,
            "teacher_id": teacher_id,
            "learner_id": learner_id,
            "skill_taught": skill_taught,
            "session_date": scheduled_date.isoformat(),
            "start_time": scheduled_time.strftime("%H:%M:%S"),
            "duration_minutes": duration_minutes,
            "session_mode": session_mode,
            "session_status": "Scheduled"
        }), 201

    except SQLAlchemyError:

        app.logger.exception("Error scheduling session")

        return jsonify({
            "success": False,
            "message": "Unable to schedule the session."
        }), 500


# --------------------------------------------------
# HELPER: UPDATE LEARNING PROGRESS
# --------------------------------------------------

def update_learning_progress(
    connection,
    user_id,
    skill_name,
    duration_minutes
):
    """
    Update the learner's progress after a completed session.

    Rules:
    - 10 XP per completed learning session.
    - Learning hours use the actual session duration.
    - 1 goal for every 5 completed sessions.
    - Streak increases for consecutive calendar days.
    """

    skill_name = (skill_name or "General Learning").strip()[:100]
    today = date.today()

    # Lock the user row so simultaneous completed sessions
    # cannot create duplicate progress rows for the same user.
    connection.execute(
        text("""
            SELECT user_id
            FROM users
            WHERE user_id = :user_id
            FOR UPDATE
        """),
        {"user_id": user_id}
    ).first()

    progress = connection.execute(
        text("""
            SELECT
                progress_id,
                sessions_completed,
                learning_hours,
                xp_points,
                goals_achieved,
                current_streak,
                last_activity_date
            FROM learning_progress
            WHERE user_id = :user_id
              AND LOWER(TRIM(skill_name)) = LOWER(TRIM(:skill_name))
            ORDER BY progress_id
            LIMIT 1
            FOR UPDATE
        """),
        {
            "user_id": user_id,
            "skill_name": skill_name
        }
    ).mappings().first()

    additional_hours = round(duration_minutes / 60, 2)

    if not progress:

        sessions_completed = 1
        learning_hours = additional_hours
        xp_points = 10
        goals_achieved = 0
        current_streak = 1

        connection.execute(
            text("""
                INSERT INTO learning_progress
                (
                    user_id,
                    skill_name,
                    sessions_completed,
                    learning_hours,
                    xp_points,
                    goals_achieved,
                    current_streak,
                    last_activity_date,
                    updated_at
                )
                VALUES
                (
                    :user_id,
                    :skill_name,
                    :sessions_completed,
                    :learning_hours,
                    :xp_points,
                    :goals_achieved,
                    :current_streak,
                    :last_activity_date,
                    NOW()
                )
            """),
            {
                "user_id": user_id,
                "skill_name": skill_name,
                "sessions_completed": sessions_completed,
                "learning_hours": learning_hours,
                "xp_points": xp_points,
                "goals_achieved": goals_achieved,
                "current_streak": current_streak,
                "last_activity_date": today
            }
        )

    else:

        sessions_completed = int(
            progress["sessions_completed"] or 0
        ) + 1

        learning_hours = round(
            float(progress["learning_hours"] or 0)
            + additional_hours,
            2
        )

        xp_points = int(progress["xp_points"] or 0) + 10

        # One goal is achieved for every five completed sessions.
        goals_achieved = sessions_completed // 5

        last_activity = progress["last_activity_date"]

        if hasattr(last_activity, "date"):
            last_activity = last_activity.date()

        previous_streak = int(
            progress["current_streak"] or 0
        )

        if last_activity == today:
            current_streak = previous_streak

        elif last_activity == today - timedelta(days=1):
            current_streak = previous_streak + 1

        else:
            current_streak = 1

        connection.execute(
            text("""
                UPDATE learning_progress
                SET sessions_completed = :sessions_completed,
                    learning_hours = :learning_hours,
                    xp_points = :xp_points,
                    goals_achieved = :goals_achieved,
                    current_streak = :current_streak,
                    last_activity_date = :last_activity_date,
                    updated_at = NOW()
                WHERE progress_id = :progress_id
            """),
            {
                "sessions_completed": sessions_completed,
                "learning_hours": learning_hours,
                "xp_points": xp_points,
                "goals_achieved": goals_achieved,
                "current_streak": current_streak,
                "last_activity_date": today,
                "progress_id": progress["progress_id"]
            }
        )

    return {
        "skill_name": skill_name,
        "sessions_completed": sessions_completed,
        "learning_hours": learning_hours,
        "xp_points": xp_points,
        "goals_achieved": goals_achieved,
        "current_streak": current_streak
    }
# --------------------------------------------------
# API: GET LEARNING PROGRESS
# --------------------------------------------------

@app.route("/api/learning-progress", methods=["GET"])
@login_required
def get_learning_progress():

    user_id = session["user_id"]

    try:

        with db.engine.connect() as connection:

            progress_rows = connection.execute(
                text("""
                    SELECT
                        progress_id,
                        skill_name,
                        sessions_completed,
                        learning_hours,
                        xp_points,
                        goals_achieved,
                        current_streak,
                        last_activity_date,
                        updated_at
                    FROM learning_progress
                    WHERE user_id = :user_id
                    ORDER BY sessions_completed DESC, skill_name ASC
                """),
                {"user_id": user_id}
            ).mappings().all()

        progress_list = []

        total_sessions = 0
        total_learning_hours = 0
        total_xp_points = 0
        total_goals_achieved = 0
        current_streak = 0

        for row in progress_rows:

            item = dict(row)

            item["sessions_completed"] = int(
                item["sessions_completed"] or 0
            )

            item["learning_hours"] = float(
                item["learning_hours"] or 0
            )

            item["xp_points"] = int(item["xp_points"] or 0)

            item["goals_achieved"] = int(
                item["goals_achieved"] or 0
            )

            item["current_streak"] = int(
                item["current_streak"] or 0
            )

            for field in ["last_activity_date", "updated_at"]:
                if item.get(field):
                    item[field] = item[field].isoformat()

            total_sessions += item["sessions_completed"]
            total_learning_hours += item["learning_hours"]
            total_xp_points += item["xp_points"]
            total_goals_achieved += item["goals_achieved"]

            current_streak = max(
                current_streak,
                item["current_streak"]
            )

            progress_list.append(item)

        return jsonify({
            "success": True,
            "progress": progress_list,
            "summary": {
                "total_sessions": total_sessions,
                "total_learning_hours": round(
                    total_learning_hours, 2
                ),
                "total_xp_points": total_xp_points,
                "total_goals_achieved": total_goals_achieved,
                "current_streak": current_streak
            }
        }), 200

    except SQLAlchemyError:

        app.logger.exception("Error fetching learning progress")

        return jsonify({
            "success": False,
            "message": "Unable to fetch learning progress."
        }), 500

# --------------------------------------------------

# --------------------------------------------------
# API: CONFIRM SESSION COMPLETION
# --------------------------------------------------

@app.route(
    "/api/sessions/<int:session_id>/confirm",
    methods=["POST"]
)
@login_required
def confirm_session_completion(session_id):

    current_user_id = session["user_id"]

    try:

        with db.engine.begin() as connection:

            scheduled_session = connection.execute(
                text("""
                    SELECT
                        s.session_id,
                        s.teacher_id,
                        s.learner_id,
                        s.duration_minutes,
                        s.session_status,
                        s.teacher_confirmed,
                        s.learner_confirmed,
                        s.credits_transferred,

                        CASE
                            WHEN s.teacher_id = er.sender_id
                                THEN er.skill_offered
                            ELSE er.skill_requested
                        END AS skill_taught

                    FROM sessions s

                    JOIN exchange_requests er
                        ON er.request_id = s.request_id

                    WHERE s.session_id = :session_id
                    FOR UPDATE
                """),
                {"session_id": session_id}
            ).mappings().first()

            if not scheduled_session:
                return jsonify({
                    "success": False,
                    "message": "Session not found."
                }), 404

            teacher_id = scheduled_session["teacher_id"]
            learner_id = scheduled_session["learner_id"]

            if current_user_id not in [teacher_id, learner_id]:
                return jsonify({
                    "success": False,
                    "message": "You are not a participant in this session."
                }), 403

            if scheduled_session["session_status"] == "Completed":
                return jsonify({
                    "success": False,
                    "message": "This session has already been completed.",
                    "credits_transferred": float(
                        scheduled_session["credits_transferred"] or 0
                    )
                }), 409

            if scheduled_session["session_status"] == "Cancelled":
                return jsonify({
                    "success": False,
                    "message": "A cancelled session cannot be completed."
                }), 409

            # Determine which participant is confirming.

            if current_user_id == teacher_id:

                if scheduled_session["teacher_confirmed"]:
                    return jsonify({
                        "success": False,
                        "message": "You have already confirmed this session."
                    }), 409

                teacher_will_confirm = True
                learner_will_confirm = bool(
                    scheduled_session["learner_confirmed"]
                )

            else:

                if scheduled_session["learner_confirmed"]:
                    return jsonify({
                        "success": False,
                        "message": "You have already confirmed this session."
                    }), 409

                teacher_will_confirm = bool(
                    scheduled_session["teacher_confirmed"]
                )
                learner_will_confirm = True

            # If only one participant has confirmed,
            # save confirmation and wait for the other participant.

            if not (
                teacher_will_confirm and learner_will_confirm
            ):

                if current_user_id == teacher_id:

                    connection.execute(
                        text("""
                            UPDATE sessions
                            SET teacher_confirmed = 1
                            WHERE session_id = :session_id
                        """),
                        {"session_id": session_id}
                    )

                    other_user_id = learner_id

                else:

                    connection.execute(
                        text("""
                            UPDATE sessions
                            SET learner_confirmed = 1
                            WHERE session_id = :session_id
                        """),
                        {"session_id": session_id}
                    )

                    other_user_id = teacher_id

                create_notification(
                    connection,
                    other_user_id,
                    "Session Completion Confirmation",
                    (
                        f"{session.get('full_name', 'Your exchange partner')} "
                        f"confirmed that session #{session_id} is complete. "
                        "Please confirm the session too."
                    ),
                    "Session Confirmation"
                )

                return jsonify({
                    "success": True,
                    "completed": False,
                    "message": (
                        "Your confirmation has been saved. "
                        "Waiting for the other participant to confirm."
                    ),
                    "teacher_confirmed": teacher_will_confirm,
                    "learner_confirmed": learner_will_confirm
                }), 200

            # Both participants have confirmed.

            duration_minutes = int(
                scheduled_session["duration_minutes"]
            )

            skill_taught = (
                scheduled_session["skill_taught"]
                or "General Learning"
            )

            # Only sessions of at least 60 minutes
            # transfer one credit.

            credits_to_transfer = (
                1.00 if duration_minutes >= 60 else 0.00
            )

            # Check learner balance BEFORE making any completion
            # or learning progress updates.

            if credits_to_transfer > 0:

                connection.execute(
                    text("""
                        SELECT user_id
                        FROM users
                        WHERE user_id = :learner_id
                        FOR UPDATE
                    """),
                    {"learner_id": learner_id}
                ).first()

                learner_balance = get_credit_balance(
                    connection,
                    learner_id
                )

                if learner_balance < credits_to_transfer:
                    return jsonify({
                        "success": False,
                        "message": (
                            "The learner does not have enough credits "
                            "to complete the credit transfer. Please "
                            "contact the administrator."
                        )
                    }), 409

                # Deduct one credit from the learner.

                connection.execute(
                    text("""
                        INSERT INTO credit_transactions
                        (
                            user_id,
                            session_id,
                            transaction_type,
                            credits,
                            description
                        )
                        VALUES
                        (
                            :user_id,
                            :session_id,
                            'Spent',
                            1.00,
                            'Credit spent for completed learning session'
                        )
                    """),
                    {
                        "user_id": learner_id,
                        "session_id": session_id
                    }
                )

                # Add one credit to the teacher.

                connection.execute(
                    text("""
                        INSERT INTO credit_transactions
                        (
                            user_id,
                            session_id,
                            transaction_type,
                            credits,
                            description
                        )
                        VALUES
                        (
                            :user_id,
                            :session_id,
                            'Earned',
                            1.00,
                            'Credit earned for teaching a completed session'
                        )
                    """),
                    {
                        "user_id": teacher_id,
                        "session_id": session_id
                    }
                )

            # Mark the session as completed.

            connection.execute(
                text("""
                    UPDATE sessions
                    SET session_status = 'Completed',
                        teacher_confirmed = 1,
                        learner_confirmed = 1,
                        credits_transferred = :credits_transferred
                    WHERE session_id = :session_id
                """),
                {
                    "session_id": session_id,
                    "credits_transferred": credits_to_transfer
                }
            )

            # Update learning progress ONLY after the session
            # has successfully passed the credit check and completion.
            # This also counts sessions shorter than 60 minutes.

            learning_progress = update_learning_progress(
                connection,
                learner_id,
                skill_taught,
                duration_minutes
            )

            # Prepare completion notification.

            if credits_to_transfer > 0:

                completion_message = (
                    f"Session #{session_id} has been completed. "
                    "One credit has been transferred from the learner "
                    "to the teacher."
                )

            else:

                completion_message = (
                    f"Session #{session_id} has been completed. "
                    "No credits were transferred because the session "
                    "was shorter than 60 minutes."
                )

            # Notify teacher.

            create_notification(
                connection,
                teacher_id,
                "Session Completed",
                completion_message,
                "Session Completed"
            )

            # Notify learner.

            create_notification(
                connection,
                learner_id,
                "Session Completed",
                completion_message,
                "Session Completed"
            )

        # Return successful completion response.

        return jsonify({
            "success": True,
            "completed": True,
            "message": completion_message,
            "session_id": session_id,
            "duration_minutes": duration_minutes,
            "credits_transferred": credits_to_transfer,
            "learning_progress": learning_progress
        }), 200

    except SQLAlchemyError:

        app.logger.exception(
            "Error confirming session completion"
        )

        return jsonify({
            "success": False,
            "message": "Unable to confirm session completion."
        }), 500

# --------------------------------------------------
# API: CANCEL A SCHEDULED SESSION
# --------------------------------------------------

@app.route(
    "/api/sessions/<int:session_id>/cancel",
    methods=["POST"]
)
@login_required
def cancel_scheduled_session(session_id):

    current_user_id = session["user_id"]

    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason", "")).strip()

    if len(reason) > 500:
        return jsonify({
            "success": False,
            "message": "Cancellation reason cannot exceed 500 characters."
        }), 400

    try:

        with db.engine.begin() as connection:

            scheduled_session = connection.execute(
                text("""
                    SELECT
                        session_id,
                        teacher_id,
                        learner_id,
                        session_status,
                        duration_minutes,
                        credits_transferred
                    FROM sessions
                    WHERE session_id = :session_id
                    FOR UPDATE
                """),
                {"session_id": session_id}
            ).mappings().first()

            if not scheduled_session:
                return jsonify({
                    "success": False,
                    "message": "Session not found."
                }), 404

            teacher_id = scheduled_session["teacher_id"]
            learner_id = scheduled_session["learner_id"]

            if current_user_id not in [teacher_id, learner_id]:
                return jsonify({
                    "success": False,
                    "message": "You are not a participant in this session."
                }), 403

            if scheduled_session["session_status"] == "Completed":
                return jsonify({
                    "success": False,
                    "message": "A completed session cannot be cancelled."
                }), 409

            if scheduled_session["session_status"] == "Cancelled":
                return jsonify({
                    "success": False,
                    "message": "This session has already been cancelled."
                }), 409

            connection.execute(
                text("""
                    UPDATE sessions
                    SET session_status = 'Cancelled'
                    WHERE session_id = :session_id
                      AND session_status = 'Scheduled'
                """),
                {"session_id": session_id}
            )

            cancelling_user_name = session.get(
                "full_name", "Your exchange partner"
            )

            cancellation_message = (
                f"{cancelling_user_name} cancelled session #{session_id}."
            )

            if reason:
                cancellation_message += f" Reason: {reason}"

            create_notification(
                connection,
                teacher_id,
                "Session Cancelled",
                cancellation_message,
                "Session Cancelled"
            )

            create_notification(
                connection,
                learner_id,
                "Session Cancelled",
                cancellation_message,
                "Session Cancelled"
            )

        return jsonify({
            "success": True,
            "message": (
                "Session cancelled successfully. "
                "Any reserved learning credit is now available again."
            ),
            "session_id": session_id,
            "session_status": "Cancelled",
            "refund_required": False
        })

    except SQLAlchemyError:

        app.logger.exception("Error cancelling scheduled session")

        return jsonify({
            "success": False,
            "message": "Unable to cancel the session."
        }), 500


# --------------------------------------------------
# API: SUBMIT A SESSION REVIEW
# --------------------------------------------------

@app.route(
    "/api/sessions/<int:session_id>/reviews",
    methods=["POST"]
)
@login_required
def submit_session_review(session_id):

    reviewer_id = session["user_id"]
    data = request.get_json(silent=True) or {}

    rating_input = data.get("rating")
    feedback = str(data.get("feedback") or "").strip()

    try:
        rating = int(rating_input)
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Please provide a rating from 1 to 5."
        }), 400

    if rating < 1 or rating > 5:
        return jsonify({
            "success": False,
            "message": "Rating must be between 1 and 5 stars."
        }), 400

    if len(feedback) > 2000:
        return jsonify({
            "success": False,
            "message": "Feedback cannot exceed 2000 characters."
        }), 400

    try:

        with db.engine.begin() as connection:

            # Lock the session row to prevent duplicate reviews
            # from simultaneous requests by the same participant.

            completed_session = connection.execute(
                text("""
                    SELECT
                        session_id,
                        teacher_id,
                        learner_id,
                        session_status
                    FROM sessions
                    WHERE session_id = :session_id
                    FOR UPDATE
                """),
                {"session_id": session_id}
            ).mappings().first()

            if not completed_session:
                return jsonify({
                    "success": False,
                    "message": "Session not found."
                }), 404

            teacher_id = completed_session["teacher_id"]
            learner_id = completed_session["learner_id"]

            if reviewer_id not in [teacher_id, learner_id]:
                return jsonify({
                    "success": False,
                    "message": "You are not a participant in this session."
                }), 403

            if completed_session["session_status"] != "Completed":
                return jsonify({
                    "success": False,
                    "message": "You can review only completed sessions."
                }), 409

            # Automatically identify the person being reviewed.

            reviewee_id = (
                learner_id if reviewer_id == teacher_id
                else teacher_id
            )

            existing_review = connection.execute(
                text("""
                    SELECT review_id
                    FROM reviews
                    WHERE session_id = :session_id
                      AND reviewer_id = :reviewer_id
                    LIMIT 1
                """),
                {
                    "session_id": session_id,
                    "reviewer_id": reviewer_id
                }
            ).first()

            if existing_review:
                return jsonify({
                    "success": False,
                    "message": "You have already reviewed this session."
                }), 409

            result = connection.execute(
                text("""
                    INSERT INTO reviews
                    (
                        session_id,
                        reviewer_id,
                        reviewee_id,
                        rating,
                        feedback
                    )
                    VALUES
                    (
                        :session_id,
                        :reviewer_id,
                        :reviewee_id,
                        :rating,
                        :feedback
                    )
                """),
                {
                    "session_id": session_id,
                    "reviewer_id": reviewer_id,
                    "reviewee_id": reviewee_id,
                    "rating": rating,
                    "feedback": feedback or None
                }
            )

            review_id = result.lastrowid

            reviewer_name = session.get(
                "full_name", "Your exchange partner"
            )

            create_notification(
                connection,
                reviewee_id,
                "New Session Review",
                (
                    f"{reviewer_name} submitted a {rating}-star "
                    f"review for session #{session_id}."
                ),
                "New Review"
            )

        return jsonify({
            "success": True,
            "message": "Your rating and feedback have been submitted.",
            "review_id": review_id,
            "session_id": session_id,
            "reviewer_id": reviewer_id,
            "reviewee_id": reviewee_id,
            "rating": rating,
            "feedback": feedback
        }), 201

    except SQLAlchemyError:

        app.logger.exception("Error submitting session review")

        return jsonify({
            "success": False,
            "message": "Unable to submit your review. Please try again."
        }), 500


# --------------------------------------------------
# API: GET REVIEWS FOR A SESSION
# --------------------------------------------------

@app.route(
    "/api/sessions/<int:session_id>/reviews",
    methods=["GET"]
)
@login_required
def get_session_reviews(session_id):

    current_user_id = session["user_id"]

    try:

        with db.engine.connect() as connection:

            scheduled_session = connection.execute(
                text("""
                    SELECT
                        session_id,
                        teacher_id,
                        learner_id,
                        session_status
                    FROM sessions
                    WHERE session_id = :session_id
                """),
                {"session_id": session_id}
            ).mappings().first()

            if not scheduled_session:
                return jsonify({
                    "success": False,
                    "message": "Session not found."
                }), 404

            if current_user_id not in [
                scheduled_session["teacher_id"],
                scheduled_session["learner_id"]
            ]:
                return jsonify({
                    "success": False,
                    "message": "You are not a participant in this session."
                }), 403

            reviews = connection.execute(
                text("""
                    SELECT
                        r.review_id,
                        r.session_id,
                        r.reviewer_id,
                        reviewer.full_name AS reviewer_name,
                        r.reviewee_id,
                        reviewee.full_name AS reviewee_name,
                        r.rating,
                        r.feedback,
                        r.created_at
                    FROM reviews r
                    JOIN users reviewer
                        ON reviewer.user_id = r.reviewer_id
                    JOIN users reviewee
                        ON reviewee.user_id = r.reviewee_id
                    WHERE r.session_id = :session_id
                    ORDER BY r.created_at DESC, r.review_id DESC
                """),
                {"session_id": session_id}
            ).mappings().all()

            my_review = connection.execute(
                text("""
                    SELECT review_id
                    FROM reviews
                    WHERE session_id = :session_id
                      AND reviewer_id = :reviewer_id
                    LIMIT 1
                """),
                {
                    "session_id": session_id,
                    "reviewer_id": current_user_id
                }
            ).first()

        serialized_reviews = []

        for review in reviews:
            item = dict(review)

            if item.get("created_at"):
                item["created_at"] = item["created_at"].isoformat()

            serialized_reviews.append(item)

        return jsonify({
            "success": True,
            "session_id": session_id,
            "session_status": scheduled_session["session_status"],
            "already_reviewed": my_review is not None,
            "reviews": serialized_reviews
        })

    except SQLAlchemyError:

        app.logger.exception("Error loading session reviews")

        return jsonify({
            "success": False,
            "message": "Unable to load session reviews."
        }), 500


# --------------------------------------------------
# API: GET A USER'S RECEIVED REVIEWS AND AVERAGE RATING
# --------------------------------------------------

@app.route(
    "/api/users/<int:user_id>/reviews",
    methods=["GET"]
)
@login_required
def get_user_reviews(user_id):

    try:

        with db.engine.connect() as connection:

            reviewed_user = connection.execute(
                text("""
                    SELECT user_id, full_name
                    FROM users
                    WHERE user_id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().first()

            if not reviewed_user:
                return jsonify({
                    "success": False,
                    "message": "User not found."
                }), 404

            rating_summary = connection.execute(
                text("""
                    SELECT
                        COUNT(*) AS total_reviews,
                        COALESCE(AVG(rating), 0) AS average_rating
                    FROM reviews
                    WHERE reviewee_id = :user_id
                """),
                {"user_id": user_id}
            ).mappings().first()

            reviews = connection.execute(
                text("""
                    SELECT
                        r.review_id,
                        r.session_id,
                        r.reviewer_id,
                        reviewer.full_name AS reviewer_name,
                        r.rating,
                        r.feedback,
                        r.created_at
                    FROM reviews r
                    JOIN users reviewer
                        ON reviewer.user_id = r.reviewer_id
                    WHERE r.reviewee_id = :user_id
                    ORDER BY r.created_at DESC, r.review_id DESC
                """),
                {"user_id": user_id}
            ).mappings().all()

        serialized_reviews = []

        for review in reviews:
            item = dict(review)

            if item.get("created_at"):
                item["created_at"] = item["created_at"].isoformat()

            serialized_reviews.append(item)

        return jsonify({
            "success": True,
            "user_id": user_id,
            "full_name": reviewed_user["full_name"],
            "total_reviews": int(rating_summary["total_reviews"] or 0),
            "average_rating": round(
                float(rating_summary["average_rating"] or 0), 2
            ),
            "reviews": serialized_reviews
        })

    except SQLAlchemyError:

        app.logger.exception("Error loading user reviews")

        return jsonify({
            "success": False,
            "message": "Unable to load user reviews."
        }), 500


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
