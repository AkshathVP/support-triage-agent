"""Builds a healthy workspace, then plants one fault in it."""
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).parent / "target" / "app.py"


def edit_json(ws, name, change):
    path = ws / name
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, indent=2))


def edit_code(ws, old, new):
    path = ws / "app.py"
    source = path.read_text()
    assert source.count(old) == 1, f"fault no longer applies: {old}"
    path.write_text(source.replace(old, new))


def sql(ws, statement):
    db = sqlite3.connect(ws / "claims.db")
    with db:
        db.execute(statement)
    db.close()


# name: (category, faulty file, how to plant it)
FAULTS = {
    "f01": ("config", "config.json", lambda w: edit_json(w, "config.json", lambda d: d.pop("db_path"))),
    "f02": ("config", "config.json", lambda w: edit_json(w, "config.json", lambda d: d.update(db_path="claim.db"))),
    "f03": ("config", "config.json", lambda w: edit_json(w, "config.json", lambda d: d.update(max_claim="50000"))),
    "f04": ("config", "config.json", lambda w: edit_json(w, "config.json", lambda d: d.update(exchange_rate=0))),
    "f05": ("request", "request.json", lambda w: edit_json(w, "request.json", lambda d: d.pop("amount"))),
    "f06": ("request", "request.json", lambda w: edit_json(w, "request.json", lambda d: d.update(amount="4000"))),
    "f07": ("request", "request.json", lambda w: (w / "request.json").write_text('{"policy_id": "P1", "amount": 4000,}')),
    "f08": ("request", "request.json", lambda w: edit_json(w, "request.json", lambda d: d.update(policy_id="p1"))),
    "f09": ("code", "app.py", lambda w: edit_code(w, "p.coverage_limit,", "p.coverage_limt,")),
    "f10": ("code", "app.py", lambda w: edit_code(w, "h.id = p.holder_id", "h.id = p.rowid")),
    "f11": ("code", "app.py", lambda w: edit_code(w, "amount > min(", "amount < min(")),
    "f12": ("database_schema", "claims.db", lambda w: sql(w, "ALTER TABLE holders RENAME TO holder")),
    "f13": ("data", "claims.db", lambda w: sql(w, "UPDATE policies SET status='active ' WHERE id='P1'")),
    "f14": ("data", "claims.db", lambda w: sql(w, "UPDATE policies SET coverage_limit=NULL WHERE id='P1'")),
    "f15": ("dependency", "rules.json", lambda w: (w / "rules.json").unlink()),
}


def build(ws, fault=None):
    ws = Path(ws)
    shutil.copy(APP, ws / "app.py")
    (ws / "config.json").write_text(json.dumps(
        {"db_path": "claims.db", "max_claim": 50000, "exchange_rate": 1}, indent=2))
    (ws / "rules.json").write_text(json.dumps({"min_amount": 100}, indent=2))
    (ws / "request.json").write_text(json.dumps({"policy_id": "P1", "amount": 4000}, indent=2))
    for statement in (
        "CREATE TABLE holders(id INTEGER PRIMARY KEY, kyc_verified INTEGER)",
        "CREATE TABLE policies(id TEXT, holder_id INTEGER, status TEXT, coverage_limit REAL)",
        "INSERT INTO holders VALUES (1, 0), (2, 1)",
        "INSERT INTO policies VALUES ('P1', 2, 'active', 10000), ('P2', 1, 'lapsed', 5000)",
    ):
        sql(ws, statement)
    if fault:
        FAULTS[fault][2](ws)
    run = subprocess.run([sys.executable, "app.py"], cwd=ws, capture_output=True, text=True, timeout=30)
    return run.stdout.strip()
