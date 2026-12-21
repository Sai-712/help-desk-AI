"""Pydantic schemas and domain exceptions for Campus Helpdesk AI."""

from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, StrictBool, field_validator


class HelpdeskError(Exception):
    """Base exception for expected application errors."""


class PolicyLoadError(HelpdeskError):
    """Raised when a college policy cannot be loaded."""


class StudentDatabaseError(HelpdeskError):
    """Raised when the student database cannot be loaded or parsed."""


class LLMIntegrationError(HelpdeskError):
    """Raised when the LLM API call fails or returns invalid output."""


class HelpdeskResponse(BaseModel):
    """Validated structured response returned by the LLM."""

    model_config = ConfigDict(extra="forbid")

    category: Literal["fees", "exams", "attendance", "hostel", "other"]
    urgency: Literal["low", "medium", "high"]
    answer: str
    source_section: Optional[str] = None
    used_student_data: StrictBool
    needs_human: StrictBool

    @field_validator("answer")
    @classmethod
    def answer_must_not_be_blank(cls, value: str) -> str:
        """Ensure the answer contains non-whitespace text."""
        if not value or not value.strip():
            raise ValueError("answer must be a non-empty string")
        return value.strip()

    @field_validator("source_section")
    @classmethod
    def normalize_source_section(cls, value: Optional[str]) -> Optional[str]:
        """Normalize blank source_section strings to None."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped if stripped else None
