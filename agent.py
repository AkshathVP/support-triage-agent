"""LLM agent that investigates a workspace with read-only tools."""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

TICKET = ("Ticket: the claim in request.json (policy P1, amount 4000, an active policy "
          "with a 10000 limit and a verified holder) should be APPROVED but is not.")

TOOLS = """Reply with ONE JSON object and nothing else.
To investigate, use one of:
{"action": "list_files"}
{"action": "read_file", "name": "app.log"}
{"action": "query_db", "sql": "SELECT ..."}
To finish:
{"action": "diagnose", "category": "config|request|code|database_schema|data|dependency",
 "file": "the one file to fix", "evidence": ["exact text copied from a tool result"],
 "root_cause": "...", "fix": "..."}"""

PROMPTS = {
    "v1": "You are a support engineer. Find the root cause.\n" + TOOLS,
    "v2": "You are a support engineer. Method: read app.log first; list at least two "
          "hypotheses to yourself; test each against files and database rows before "
          "deciding. A crash line shows where it failed, not necessarily why. Check the "
          "database for hidden whitespace, NULLs and wrong names. Evidence must be copied "
          "exactly from tool results.\n" + TOOLS,
}


def run_tool(ws, call):
    action = call.get("action")
    if action == "list_files":
        return "\n".join(sorted(p.name for p in ws.iterdir() if p.is_file()))
    if action == "read_file":
        path = ws / Path(str(call.get("name", ""))).name
        if not path.is_file() or path.suffix == ".db":
            return "error: no readable file with that name"
        return path.read_text()[:4000]
    if action == "query_db":
        try:
            db = sqlite3.connect(f"file:{ws / 'claims.db'}?mode=ro", uri=True)
            rows = db.execute(str(call.get("sql", ""))).fetchmany(20)
            db.close()
            return repr(rows)
        except (sqlite3.Error, sqlite3.Warning) as exc:
            return f"error: {exc}"
    return "error: unknown action"


def ask_groq(messages):
    key = os.environ["GROQ_API_KEY"]
    body = json.dumps({"model": MODEL, "messages": messages, "temperature": 0,
                       "response_format": {"type": "json_object"}}).encode()
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
               "User-Agent": "support-triage-agent/1.0"}
    for attempt in range(6):
        try:
            request = urllib.request.Request(URL, data=body, headers=headers)
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            if exc.code not in (400, 429, 500, 502, 503) or attempt == 5:
                raise RuntimeError(f"Groq {exc.code}: {detail}") from exc
            time.sleep(float(exc.headers.get("retry-after") or 2 ** attempt))


def grounded(evidence, seen):
    """True only if every quoted piece of evidence really appeared in a tool result."""
    def clean(text):
        return " ".join(str(text).split())
    haystack = clean("\n".join(seen))
    return (isinstance(evidence, list) and bool(evidence)
            and all(clean(item) and clean(item) in haystack for item in evidence))


def investigate(ws, prompt="v2", llm=ask_groq, max_steps=8):
    ws = Path(ws)
    messages = [{"role": "system", "content": PROMPTS[prompt]},
                {"role": "user", "content": TICKET}]
    seen = []
    for step in range(1, max_steps + 1):
        if step == max_steps:
            messages.append({"role": "user", "content": "Last step: reply with diagnose now."})
        reply = llm(messages)
        messages.append({"role": "assistant", "content": reply})
        try:
            call = json.loads(reply)
            assert isinstance(call, dict)
        except (json.JSONDecodeError, AssertionError):
            messages.append({"role": "user", "content": "That was not a JSON object."})
            continue
        if call.get("action") == "diagnose":
            call.update(steps=step, grounded=grounded(call.get("evidence"), seen))
            return call
        result = run_tool(ws, call)
        seen.append(result)
        messages.append({"role": "user", "content": "Tool result:\n" + result})
    return {"category": None, "file": None, "steps": max_steps, "grounded": False}
