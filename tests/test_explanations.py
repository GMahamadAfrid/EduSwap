
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_all_students_for_ai
from ai_engine import RecommendationEngine, ExplanationEngine


def test_explanations():
    students = get_all_students_for_ai()

    assert len(students) > 0, "No students found in database"

    recommendation_engine = RecommendationEngine()
    explanation_engine = ExplanationEngine()

    for student in students:
        recommendations = recommendation_engine.generate_recommendations(
            student, students
        )

        for recommendation in recommendations:
            explanation = explanation_engine.explain_recommendation(
                recommendation
            )

            assert "match_category" in explanation
            assert "summary" in explanation
            assert "reasons" in explanation
