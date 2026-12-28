
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_engine import FeedbackEngine


def test_feedback():
    feedback = FeedbackEngine()

    feedback.record_feedback(1, 2, 5, "Very helpful session")
    feedback.record_feedback(1, 2, 4, "Good teaching")
    feedback.record_feedback(3, 2, 5, "Excellent explanation")

    average_rating = feedback.get_average_rating(2)
    feedback_score = feedback.get_feedback_score(2)
    history = feedback.get_feedback_history(2)

    print("Average Rating:", average_rating)
    print("Feedback Score:", feedback_score)
    print("Feedback History:", history)

    assert average_rating is not None
    assert 0 <= average_rating <= 5
    assert isinstance(feedback_score, dict)
    assert len(history) >= 3
