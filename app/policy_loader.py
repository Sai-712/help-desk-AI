"""Tenant-isolated policy loader for college Markdown files."""

from pathlib import Path
from typing import Tuple

from app.schemas import PolicyLoadError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POLICIES_DIR = PROJECT_ROOT / "policies"

COLLEGES: dict[str, tuple[str, str]] = {
    "A": ("Sunrise College", "college_a.md"),
    "B": ("Lakeview Institute", "college_b.md"),
}


def normalize_college_id(college_id: str) -> str:
    """Validate and normalize a college identifier ('A' or 'B')."""
    if not isinstance(college_id, str):
        raise PolicyLoadError("College ID must be a string ('A' or 'B').")
    normalized = college_id.strip().upper()
    if normalized not in COLLEGES:
        raise PolicyLoadError(
            f"Invalid college '{college_id}'. Supported colleges are: A, B."
        )
    return normalized


def load_policy(
    college_id: str,
    policies_dir: Path | None = None,
) -> Tuple[str, str]:
    """Load ONLY the selected college's policy file.

    Returns a tuple of (college_name, policy_markdown).
    """
    normalized = normalize_college_id(college_id)
    college_name, filename = COLLEGES[normalized]
    base_dir = policies_dir if policies_dir is not None else DEFAULT_POLICIES_DIR
    policy_path = base_dir / filename

    if not policy_path.is_file():
        raise PolicyLoadError(
            f"Policy file not found for College {normalized}: {policy_path}"
        )

    try:
        content = policy_path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise PolicyLoadError(
            f"Unable to read policy file for College {normalized}: {exc}"
        ) from exc

    if not content:
        raise PolicyLoadError(
            f"Policy file for College {normalized} is empty: {policy_path}"
        )

    return college_name, content
