
# ============================================================
# EDUSWAP - DATABASE CONNECTION AND DATA ACCESS
# Member 2 - Database and AI Integration
# ============================================================

import os
import mysql.connector

from dotenv import load_dotenv
from mysql.connector import Error


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# 1. DATABASE CONNECTION
# ============================================================

def get_db_connection():

    try:

        connection = mysql.connector.connect(

            host=os.getenv("DB_HOST", "127.0.0.1"),

            port=int(os.getenv("DB_PORT", "3306")),

            user=os.getenv("DB_USER", "root"),

            password=os.getenv("DB_PASSWORD", ""),

            database=os.getenv("DB_NAME", "eduswap")

        )

        return connection

    except Error as error:

        print("Database connection error:", error)

        return None


# ============================================================
# 2. TEST DATABASE CONNECTION
# ============================================================

def test_db_connection():

    connection = get_db_connection()

    if connection is None:

        print("Database connection failed.")

        return False

    try:

        if connection.is_connected():

            print("Database connected successfully!")

            print("Database: eduswap")

            return True

        print("Database connection is not active.")

        return False

    except Error as error:

        print("Connection test error:", error)

        return False

    finally:

        if connection.is_connected():

            connection.close()


# ============================================================
# 3. GET ALL STUDENTS FOR AI
# Retrieves student details, profiles and skills
# ============================================================

def get_all_students_for_ai():

    connection = get_db_connection()

    if connection is None:

        raise Exception("Database connection failed")

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""

            SELECT

                s.student_id,

                s.name,

                s.email,

                s.phone,

                s.account_status,

                sp.college,

                sp.department,

                sp.semester,

                sp.bio,

                sp.preferred_mode,

                sp.availability,

                sp.location,

                sk.skill_name,

                ss.skill_type,

                ss.proficiency_level,

                ss.interest_level

            FROM students s

            LEFT JOIN student_profiles sp

                ON s.student_id = sp.student_id

            LEFT JOIN student_skills ss

                ON s.student_id = ss.student_id

            LEFT JOIN skills sk

                ON ss.skill_id = sk.skill_id

            WHERE s.account_status = 'active'

            ORDER BY s.student_id

        """)

        rows = cursor.fetchall()

        students = {}

        for row in rows:

            student_id = row["student_id"]

            if student_id not in students:

                students[student_id] = {

                    "student_id": student_id,

                    "name": row["name"],

                    "email": row["email"],

                    "phone": row["phone"],

                    "account_status": row["account_status"],

                    "college": row["college"],

                    "department": row["department"],

                    "semester": row["semester"],

                    "bio": row["bio"],

                    "preferred_mode": row["preferred_mode"],

                    "availability": row["availability"],

                    "location": row["location"],

                    "teach_skills": [],

                    "learn_skills": []

                }

            if row["skill_name"]:

                if row["skill_type"] == "teach":

                    if row["skill_name"] not in students[student_id]["teach_skills"]:

                        students[student_id]["teach_skills"].append(
                            row["skill_name"]
                        )

                elif row["skill_type"] == "learn":

                    if row["skill_name"] not in students[student_id]["learn_skills"]:

                        students[student_id]["learn_skills"].append(
                            row["skill_name"]
                        )

        return list(students.values())

    except Error as error:

        print("Error fetching AI students:", error)

        raise

    finally:

        cursor.close()

        connection.close()


# ============================================================
# 4. GET ONE STUDENT BY ID
# Retrieves a particular student's details and skills
# ============================================================

def get_student_by_id(student_id):

    connection = get_db_connection()

    if connection is None:

        raise Exception("Database connection failed")

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""

            SELECT

                s.student_id,

                s.name,

                s.email,

                s.phone,

                s.account_status,

                sp.college,

                sp.department,

                sp.semester,

                sp.bio,

                sp.preferred_mode,

                sp.availability,

                sp.location,

                sk.skill_name,

                ss.skill_type,

                ss.proficiency_level,

                ss.interest_level

            FROM students s

            LEFT JOIN student_profiles sp

                ON s.student_id = sp.student_id

            LEFT JOIN student_skills ss

                ON s.student_id = ss.student_id

            LEFT JOIN skills sk

                ON ss.skill_id = sk.skill_id

            WHERE s.student_id = %s

            ORDER BY s.student_id

        """, (student_id,))

        rows = cursor.fetchall()

        if not rows:

            return None

        student = {

            "student_id": rows[0]["student_id"],

            "name": rows[0]["name"],

            "email": rows[0]["email"],

            "phone": rows[0]["phone"],

            "account_status": rows[0]["account_status"],

            "college": rows[0]["college"],

            "department": rows[0]["department"],

            "semester": rows[0]["semester"],

            "bio": rows[0]["bio"],

            "preferred_mode": rows[0]["preferred_mode"],

            "availability": rows[0]["availability"],

            "location": rows[0]["location"],

            "teach_skills": [],

            "learn_skills": []

        }

        for row in rows:

            if not row["skill_name"]:

                continue

            if row["skill_type"] == "teach":

                if row["skill_name"] not in student["teach_skills"]:

                    student["teach_skills"].append(row["skill_name"])

            elif row["skill_type"] == "learn":

                if row["skill_name"] not in student["learn_skills"]:

                    student["learn_skills"].append(row["skill_name"])

        return student

    except Error as error:

        print("Error fetching student:", error)

        raise

    finally:

        cursor.close()

        connection.close()


# ============================================================
# 5. SYNC FLASK USER PROFILE WITH AI DATABASE
#
# Copies Flask user details into:
# students
# student_profiles
# skills
# student_skills
# ============================================================

def sync_user_to_ai(user_id):

    connection = get_db_connection()

    if connection is None:

        raise Exception("Database connection failed")

    cursor = connection.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # GET FLASK USER AND PROFILE INFORMATION
        # ----------------------------------------------------

        cursor.execute("""

            SELECT

                u.full_name,

                u.email,

                u.mobile,

                u.password_hash,

                p.college_name,

                p.department,

                p.study_year,

                p.about,

                p.teach_skills,

                p.learn_skills,

                p.available_days,

                p.preferred_time,

                p.learning_mode

            FROM users u

            LEFT JOIN profiles p

                ON u.user_id = p.user_id

            WHERE u.user_id = %s

        """, (user_id,))

        user = cursor.fetchone()

        if not user:

            raise Exception("User not found")

        # ----------------------------------------------------
        # INSERT OR UPDATE AI STUDENT ACCOUNT
        # ----------------------------------------------------

        cursor.execute("""

            INSERT INTO students

            (
                name,
                email,
                password_hash,
                phone,
                account_status
            )

            VALUES (%s, %s, %s, %s, 'active')

            ON DUPLICATE KEY UPDATE

                name = VALUES(name),

                password_hash = VALUES(password_hash),

                phone = VALUES(phone)

        """, (

            user["full_name"],

            user["email"],

            user["password_hash"],

            user["mobile"]

        ))

        # ----------------------------------------------------
        # GET AI STUDENT ID
        # ----------------------------------------------------

        cursor.execute("""

            SELECT student_id

            FROM students

            WHERE email = %s

        """, (user["email"],))

        student = cursor.fetchone()

        if not student:

            raise Exception("AI student creation failed")

        student_id = student["student_id"]

        # ----------------------------------------------------
        # CHECK LEARNING MODE
        # ----------------------------------------------------

        mode = (user["learning_mode"] or "online").strip().lower()

        if mode not in ["online", "offline", "both"]:

            mode = "online"

        # ----------------------------------------------------
        # COMBINE AVAILABILITY INFORMATION
        # ----------------------------------------------------

        availability = ", ".join(

            value.strip()

            for value in [

                user["available_days"],

                user["preferred_time"]

            ]

            if value and value.strip()

        )

        # ----------------------------------------------------
        # INSERT OR UPDATE AI STUDENT PROFILE
        # ----------------------------------------------------

        cursor.execute("""

            INSERT INTO student_profiles

            (
                student_id,

                college,

                department,

                semester,

                bio,

                preferred_mode,

                availability

            )

            VALUES (%s, %s, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE

                college = VALUES(college),

                department = VALUES(department),

                semester = VALUES(semester),

                bio = VALUES(bio),

                preferred_mode = VALUES(preferred_mode),

                availability = VALUES(availability)

        """, (

            student_id,

            user["college_name"],

            user["department"],

            user["study_year"],

            user["about"],

            mode,

            availability

        ))

        # ----------------------------------------------------
        # REMOVE OLD AI STUDENT SKILLS
        # ----------------------------------------------------

        cursor.execute("""

            DELETE FROM student_skills

            WHERE student_id = %s

        """, (student_id,))

        # ----------------------------------------------------
        # ADD TEACHING AND LEARNING SKILLS
        # ----------------------------------------------------

        for skill_type in ["teach", "learn"]:

            skills_text = user[f"{skill_type}_skills"] or ""

            skill_list = sorted(set(

                skill.strip()

                for skill in skills_text.split(",")

                if skill.strip()

            ))

            for skill in skill_list:

                # Add skill to the catalogue if it does not exist

                cursor.execute("""

                    INSERT IGNORE INTO skills

                    (skill_name)

                    VALUES (%s)

                """, (skill,))

                # Get skill ID

                cursor.execute("""

                    SELECT skill_id

                    FROM skills

                    WHERE skill_name = %s

                """, (skill,))

                skill_record = cursor.fetchone()

                if not skill_record:

                    raise Exception(
                        f"Unable to retrieve skill ID for {skill}"
                    )

                skill_id = skill_record["skill_id"]

                # Connect student with skill

                cursor.execute("""

                    INSERT INTO student_skills

                    (
                        student_id,

                        skill_id,

                        skill_type

                    )

                    VALUES (%s, %s, %s)

                """, (

                    student_id,

                    skill_id,

                    skill_type

                ))

        # ----------------------------------------------------
        # SAVE DATABASE CHANGES
        # ----------------------------------------------------

        connection.commit()

        return student_id

    except Exception:

        connection.rollback()

        raise

    finally:

        cursor.close()

        connection.close()


# ============================================================
# MAIN FUNCTION
# TEST DATABASE CONNECTION
# ============================================================

if __name__ == "__main__":

    print("\nEDUSWAP DATABASE TEST")

    if test_db_connection():

        print("\nFetching AI student details...\n")

        students = get_all_students_for_ai()

        print("Total active AI students:", len(students))

        for student in students:

            print("--------------------------------")

            print("Student ID:", student["student_id"])

            print("Name:", student["name"])

            print("Email:", student["email"])

            print("College:", student["college"])

            print("Teaching Skills:", student["teach_skills"])

            print("Learning Skills:", student["learn_skills"])

        print("--------------------------------")

        print("\nDatabase test completed successfully.")
