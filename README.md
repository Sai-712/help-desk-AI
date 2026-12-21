# Campus Helpdesk AI
Stack & Model: Python 3.12, Gemini (`gemini-3-flash-preview`) / OpenAI (`gpt-4o-mini`), Pydantic, SQLite, argparse.
Architecture: `cli.py` -> `assistant.py` (tool-calling + Pydantic) -> `policy_loader.py` & `tools.py` (tenant isolation) -> `database.py` (SQLite tickets).
1. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `cp .env.example .env` (add `GEMINI_API_KEY` or `OPENAI_API_KEY`)
3. `python -m app.cli ask --college A --student A101 "Can I write the exam?"`
4. `python -m app.cli ask --college B --student B201 "What is my fee due?"`
5. `python -m app.cli tickets`
6. `pytest -v`
Notes: Enforces strict per-college policy/student isolation in Python; escalates unknown answers to SQLite tickets.
