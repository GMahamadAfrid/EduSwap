
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_all_students_for_ai
from ai_engine import RecommendationEngine


def test_ai_database_integration():
    students = get_all_students_for_ai()

    assert len(students) > 0, "No students found in MySQL database"

    engine = RecommendationEngine()

    print("\nTotal Students:", len(students))

    for student in students:
        recommendations = engine.generate_recommendations(
            student, students
        )

        print("\nStudent:", student["name"])

        for recommendation in recommendations:
            print("Recommended:", recommendation["name"])
            print("Compatibility:", recommendation["compatibility_score"])

            assert recommendation["student_id"] != student["student_id"]
            assert 0 <= recommendation["compatibility_score"] <= 100
