"""Student record lookup tool with backend-enforced tenant isolation."""

import json
from pathlib import Path
from typing import Any

from app.policy_loader import normalize_college_id
from app.schemas import StudentDatabaseError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STUDENTS_PATH = PROJECT_ROOT / "data" / "students.json"

GET_STUDENT_RECORD_TOOL_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "get_student_record",
        "description": (
            "Fetch the student's personal record (attendance percentage, fee due "
            "amount, fee due date, and hostel residency status). Call this only "
            "when the question requires personal student data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {
                    "type": "string",
                    "description": "The student's unique ID (e.g., A101).",
                }
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
}


def load_students(students_path: Path | None = None) -> list[dict[str, Any]]:
    """Load and validate the JSON student database."""
    path = students_path if students_path is not None else DEFAULT_STUDENTS_PATH
    if not path.is_file():
        raise StudentDatabaseError(f"Student database file not found: {path}")

    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        raise StudentDatabaseError(
            f"Invalid student database JSON in {path}: {exc}"
        ) from exc

    if not isinstance(data, list):
        raise StudentDatabaseError(
            f"Student database must be a JSON array, got {type(data).__name__}."
        )

    return data


def get_student_record(
    student_id: str,
    selected_college: str,
    students_path: Path | None = None,
    authenticated_student_id: str | None = None,
) -> dict[str, Any]:
    """Return a student's record ONLY if they belong to the selected college.

    Backend tenant isolation is enforced here regardless of what the LLM passes.
    """
    college = normalize_college_id(selected_college)
    if not isinstance(student_id, str) or not student_id.strip():
        return {"error": "Invalid student_id provided."}

    requested_id = student_id.strip().upper()

    if authenticated_student_id is not None:
        auth_id = authenticated_student_id.strip().upper()
        if requested_id != auth_id:
            return {
                "error": (
                    "Access denied: you may only look up the authenticated "
                    "student's own record."
                )
            }

    students = load_students(students_path=students_path)

    for record in students:
        if not isinstance(record, dict):
            continue
        record_id = str(record.get("id", "")).strip().upper()
        if record_id == requested_id:
            record_college = str(record.get("college_id", "")).strip().upper()
            if record_college != college:
                return {
                    "error": (
                        f"Access denied: student '{requested_id}' does not belong "
                        f"to College {college}."
                    )
                }
            return record

    return {"error": f"Student '{requested_id}' was not found."}
