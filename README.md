# Support Triage Agent

An LLM agent that investigates a broken insurance-claim service using read-only tools
(logs, source, config, SQL) and reports the root cause with evidence.

- 15 planted faults across config, request, code, schema, data and dependency
- Scoring on fault category and faulty file
- Evidence check: quoted evidence must appear in a tool result, which catches invented quotes
- Two prompt versions (`v1`, `v2`) for before/after comparison

## Run

Needs Python 3.10+, no packages. Get a key from https://console.groq.com/keys.

    export GROQ_API_KEY=your_key        # PowerShell: $env:GROQ_API_KEY="your_key"
    python -m unittest discover -s tests -t .
    python evaluate.py --prompt v1
    python evaluate.py --prompt v2

## Limitations

The service is small and the faults are synthetic. The evidence check confirms that a
quote exists, not that it proves the diagnosis. Scores can vary between runs.

## Results

Not yet measured. Add your own numbers here after running the evaluation.
