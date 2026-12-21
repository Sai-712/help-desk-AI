# AI Development Log

## Key Prompts Used

1. **Architecture & Scoping Prompt:**
   > Build a lightweight multi-college Campus Helpdesk AI CLI in Python 3.11+ using argparse, OpenAI native tool calling, Pydantic for strict JSON validation, and SQLite for ticket persistence. Keep the knowledge base as plain Markdown files per college with no vector DB.

2. **Tenant Isolation & Tool Calling Prompt:**
   > Implement `get_student_record(student_id)` as an OpenAI function tool, but enforce tenant isolation in Python backend code: load only the selected college's policy file, verify `college_id` matches the selected college before returning any record, and return a safe error if mismatched.

3. **Validation, Escalation & Testing Prompt:**
   > Enforce strict Pydantic validation on the structured JSON output (`category`, `urgency`, `answer`, `source_section`, `used_student_data`, `needs_human`), persist `needs_human=true` cases to SQLite (`tickets` command newest-first), and write pytest unit tests with a mocked OpenAI client.

## Mistake / Weak Implementation Caught & Fixed

- **Issue caught:** When serializing the assistant's `tool_calls` message back into `messages` in `app/assistant.py` for the second LLM round, we initially copied only `id`, `type`, and `function`, dropping `extra_content` (`google.thought_signature`). This worked in unit tests with a mock OpenAI client, but failed against live Gemini 3 (`gemini-3-flash-preview`) with HTTP `400`.
- **How it was identified & fixed:** Live testing against the Gemini OpenAI-compatible endpoint surfaced the `400` on the second round. We updated `app/assistant.py` to preserve `tc.extra_content` when present on tool call objects, and verified live tool-calling end-to-end.
