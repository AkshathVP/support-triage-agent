"""A tiny claims service: the system the agent has to troubleshoot."""
import json
import logging
import sqlite3

logging.basicConfig(filename="app.log", level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("claims")


def load(path):
    with open(path) as f:
        return json.load(f)


def decide():
    config = load("config.json")
    rules = load("rules.json")
    request = load("request.json")
    log.info("request received: %s", request)

    db = sqlite3.connect(config["db_path"])
    row = db.execute(
        "SELECT p.status, p.coverage_limit, h.kyc_verified "
        "FROM policies p JOIN holders h ON h.id = p.holder_id "
        "WHERE p.id = ?",
        (request["policy_id"],),
    ).fetchone()
    if row is None:
        return "REJECTED: policy not found"
    status, limit, kyc = row
    if status != "active":
        return "REJECTED: policy not active"
    if not kyc:
        return "REJECTED: holder not verified"
    amount = request["amount"] / config["exchange_rate"]
    if amount < rules["min_amount"]:
        return "REJECTED: below minimum"
    if amount > min(limit, config["max_claim"]):
        return "REJECTED: over limit"
    return "APPROVED"


if __name__ == "__main__":
    try:
        result = decide()
        log.info("decision: %s", result)
    except Exception:
        log.exception("claim processing failed")
        result = "ERROR"
    print(result)
