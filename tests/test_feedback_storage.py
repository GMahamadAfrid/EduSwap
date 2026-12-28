
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_db_connection
from ai_engine.feedback_storage import FeedbackStorage


def test_feedback_storage():

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT student_id
            FROM students
            WHERE account_status = 'active'
            ORDER BY student_id
            LIMIT 1
        """)

        student = cursor.fetchone()
        cursor.close()

    finally:
        connection.close()

    assert student is not None, "No active student found"

    student_id = student[0]

    storage = FeedbackStorage()
    result = storage.get_feedback_score(student_id)

    assert isinstance(result, dict)
    assert result["feedback_score"] >= 0
    assert result["total_reviews"] >= 0
    assert result["average_rating"] >= 0

    print("\nFeedback Score:", result)
    print("Feedback Storage Test: PASSED")
