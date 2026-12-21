"""Unit tests for Campus Helpdesk AI (no live API key required)."""

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.assistant import answer_question, validate_question
from app.cli import main as cli_main
from app.database import create_ticket, list_tickets
from app.policy_loader import load_policy
from app.schemas import HelpdeskResponse, LLMIntegrationError, PolicyLoadError
from app.tools import get_student_record


def _make_completion(content: str | None = None, tool_calls: list | None = None):
    """Build a minimal mock OpenAI ChatCompletion response object."""
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


def _make_tool_call(call_id: str, name: str, arguments: dict):
    """Build a minimal mock OpenAI tool call object."""
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


class MockOpenAIClient:
    """Mock OpenAI client that replays scripted completions."""

    def __init__(self, responses: list):
        self._responses = list(responses)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("No more mock responses configured")
        return self._responses.pop(0)


def test_college_a_policy_loading():
    name, content = load_policy("A")
    assert name == "Sunrise College"
    assert "Sunrise College Student Policies" in content
    assert "75%" in content
    assert "Lakeview Institute" not in content


def test_college_b_policy_loading():
    name, content = load_policy("B")
    assert name == "Lakeview Institute"
    assert "Lakeview Institute Student Policies" in content
    assert "70%" in content
    assert "Sunrise College" not in content


def test_invalid_college_rejected():
    with pytest.raises(PolicyLoadError):
        load_policy("C")


def test_cross_college_student_rejected():
    result = get_student_record(student_id="B201", selected_college="A")
    assert "error" in result
    assert "does not belong to College A" in result["error"]
    assert "attendance_percent" not in result
    assert "fee_due_rs" not in result


def test_same_college_student_allowed():
    result = get_student_record(student_id="A101", selected_college="A")
    assert result["id"] == "A101"
    assert result["college_id"] == "A"
    assert result["attendance_percent"] == 72


def test_unknown_student_rejected():
    result = get_student_record(student_id="Z999", selected_college="A")
    assert "error" in result
    assert "not found" in result["error"]


def test_empty_question_rejected():
    with pytest.raises(ValueError, match="empty"):
        validate_question("")
    with pytest.raises(ValueError, match="empty"):
        validate_question("   \n\t  ")


def test_question_length_validation():
    ok_question = "a" * 1000
    assert validate_question(ok_question) == ok_question

    too_long = "a" * 1001
    with pytest.raises(ValueError, match="1000"):
        validate_question(too_long)


def test_ticket_creation_persistence_and_ordering(tmp_path: Path):
    db_path = tmp_path / "tickets.db"
    t1 = create_ticket("A", "A101", "First question", db_path=db_path)
    time.sleep(0.01)
    t2 = create_ticket("B", "B201", "Second question", db_path=db_path)

    tickets = list_tickets(db_path=db_path)
    assert len(tickets) == 2
    # Newest first
    assert tickets[0]["id"] == t2
    assert tickets[0]["college_id"] == "B"
    assert tickets[0]["student_id"] == "B201"
    assert tickets[0]["question"] == "Second question"
    assert tickets[1]["id"] == t1
    assert tickets[1]["college_id"] == "A"


def test_invalid_ai_response_rejected():
    bad_json_client = MockOpenAIClient([_make_completion(content="not json")])
    with pytest.raises(LLMIntegrationError):
        answer_question("A", "A101", "What is the fee?", client=bad_json_client)

    bad_schema_client = MockOpenAIClient(
        [
            _make_completion(
                content=json.dumps(
                    {
                        "category": "invalid_cat",
                        "urgency": "low",
                        "answer": "Test",
                        "source_section": None,
                        "used_student_data": False,
                        "needs_human": False,
                    }
                )
            )
        ]
    )
    with pytest.raises(LLMIntegrationError):
        answer_question("A", "A101", "What is the fee?", client=bad_schema_client)


def test_llm_tool_calling_cycle_with_tenant_enforcement():
    tool_call = _make_tool_call("call_1", "get_student_record", {"student_id": "A101"})
    final_json = json.dumps(
        {
            "category": "exams",
            "urgency": "medium",
            "answer": "Your attendance is 72%, which is below Sunrise College's 75% minimum.",
            "source_section": "Exams",
            "used_student_data": True,
            "needs_human": False,
        }
    )
    client = MockOpenAIClient(
        [
            _make_completion(content=None, tool_calls=[tool_call]),
            _make_completion(content=final_json),
        ]
    )

    result = answer_question("A", "A101", "Can I write the exam?", client=client)
    assert isinstance(result, HelpdeskResponse)
    assert result.category == "exams"
    assert result.used_student_data is True
    assert result.needs_human is False
    # Verify tool result was passed back in the second call
    second_call_messages = client.calls[1]["messages"]
    tool_messages = [m for m in second_call_messages if m.get("role") == "tool"]
    assert len(tool_messages) == 1
    assert '"attendance_percent": 72' in tool_messages[0]["content"]


def test_cli_rejects_empty_question_and_missing_key(monkeypatch):
    # Empty question exits non-zero
    exit_code = cli_main(["ask", "--college", "A", "--student", "A101", "   "])
    assert exit_code == 1

    # Missing API key exits non-zero gracefully
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("app.assistant.load_dotenv", lambda: None)
    exit_code = cli_main(
        ["ask", "--college", "A", "--student", "A101", "What is the minimum attendance?"]
    )
    assert exit_code == 1
