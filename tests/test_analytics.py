
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_all_students_for_ai
from ai_engine import AnalyticsEngine


def test_analytics():
    students = get_all_students_for_ai()

    assert len(students) > 0, "No students found in database"

    analytics = AnalyticsEngine()

    analytics.load_student_data(students)

    report = analytics.generate_platform_report()

    print("\nStudent Analytics Report:")

    for section, data in report.items():
        print("\n", section)
        print(data)

    assert isinstance(report, dict)
    assert len(report) > 0
