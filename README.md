# Support Triage Agent

An LLM agent that investigates a broken insurance-claim service using read-only tools
(logs, source, config, SQL) and reports the root cause with evidence.

- 15 planted faults across config, request, code, schema, data and dependency
- Scoring on fault category and faulty file
- Evidence check: quoted evidence must appear in a tool result, which catches invented quotes
- Two prompt versions (`v1`, `v2`) for before/after comparison



