
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import (
    test_db_connection as check_database_connection,
    get_all_students_for_ai
)


def test_database_connection():

    result = check_database_connection()

    assert result is True, "Database connection failed"

    students = get_all_students_for_ai()

    assert students is not None, "Could not retrieve students"

    print("\nDatabase Test: PASSED")
    print("Students Retrieved:", len(students))
