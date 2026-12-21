"""Command-line interface for Campus Helpdesk AI."""

import argparse
import sys
from typing import Sequence

try:
    from app.assistant import answer_question
    from app.database import create_ticket, list_tickets
    from app.schemas import HelpdeskError
except ModuleNotFoundError as exc:
    print(
        f"Error: Missing dependency '{exc.name}'. "
        "Activate the virtual environment first (source .venv/bin/activate) "
        "or run: pip install -r requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="campus-helpdesk",
        description="Campus Helpdesk AI (multi-college CLI)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask_parser = subparsers.add_parser(
        "ask", help="Ask a campus helpdesk question"
    )
    ask_parser.add_argument(
        "--college",
        required=True,
        help="College ID (A or B)",
    )
    ask_parser.add_argument(
        "--student",
        required=True,
        help="Student ID (e.g., A101)",
    )
    ask_parser.add_argument(
        "question",
        help="Question to ask (max 1,000 characters)",
    )

    subparsers.add_parser(
        "tickets", help="List saved human-escalation tickets (newest first)"
    )

    return parser


def handle_ask(college: str, student: str, question: str) -> int:
    """Handle the 'ask' subcommand."""
    response = answer_question(
        college_id=college,
        student_id=student,
        question=question,
    )

    print(f"\nAnswer: {response.answer}")
    print(f"Category: {response.category}")
    print(f"Urgency: {response.urgency}")
    print(f"Policy Section: {response.source_section or 'None'}")
    if response.used_student_data:
        print("Note: Used your student record to answer this question.")

    if response.needs_human:
        ticket_id = create_ticket(
            college_id=college,
            student_id=student,
            question=question,
        )
        print(
            f"\nYour question requires staff assistance. "
            f"A support ticket (#{ticket_id}) has been created, and college staff will follow up."
        )

    return 0


def handle_tickets() -> int:
    """Handle the 'tickets' subcommand."""
    tickets = list_tickets()
    if not tickets:
        print("No support tickets found.")
        return 0

    print(f"Support Tickets ({len(tickets)} total, newest first):\n")
    for ticket in tickets:
        print(
            f"#{ticket['id']} | College {ticket['college_id']} | "
            f"Student {ticket['student_id']} | {ticket['created_at']}"
        )
        print(f"   Question: {ticket['question']}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "ask":
            return handle_ask(args.college, args.student, args.question)
        if args.command == "tickets":
            return handle_tickets()
        parser.print_help()
        return 1
    except (HelpdeskError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
