
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_all_students_for_ai, get_db_connection
from ai_engine import RecommendationEngine
from ai_engine.recommendation_storage import RecommendationStorage


def test_recommendation_storage():
    students = get_all_students_for_ai()

    assert len(students) > 0, "No students found in database"

    engine = RecommendationEngine()
    storage = RecommendationStorage()

    for student in students:
        recommendations = engine.generate_recommendations(
            student, students
        )

        storage.save_recommendations(
            student["student_id"], recommendations
        )

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT student_id, recommended_student_id, compatibility_score
            FROM recommendations
        """)

        rows = cursor.fetchall()

        print("\nStored Recommendations:")

        for row in rows:
            print(row)

        assert len(rows) > 0, "No recommendations were stored"

        cursor.close()

    finally:
        connection.close()
