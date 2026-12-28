
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_all_students_for_ai
from ai_engine import RecommendationEngine


def test_recommendations():
    students = get_all_students_for_ai()
    engine = RecommendationEngine()

    assert len(students) > 0, "No students found in database"

    for student in students:
        results = engine.generate_recommendations(student, students)

        for result in results:
            assert result["student_id"] != student["student_id"]
            assert "compatibility_score" in result
            assert 0 <= result["compatibility_score"] <= 100
