"""Run the agent on every planted fault and score it."""
import argparse
import json
import tempfile
from pathlib import Path

from agent import MODEL, PROMPTS, investigate
from faults import FAULTS, build


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", choices=PROMPTS, default="v2")
    parser.add_argument("--fault", choices=FAULTS, help="run a single fault")
    args = parser.parse_args()
    names = [args.fault] if args.fault else list(FAULTS)
    results = []
    for name in names:
        category, file, _ = FAULTS[name]
        with tempfile.TemporaryDirectory() as ws:
            build(ws, name)
            answer = investigate(ws, args.prompt)
        correct = answer.get("category") == category and answer.get("file") == file
        results.append({"fault": name, "correct": correct, "expected": [category, file], **answer})
        print(f"{name}  {'PASS' if correct else 'FAIL'}  grounded={answer['grounded']}  steps={answer['steps']}")
    score = sum(r["correct"] for r in results)
    print(f"\nCorrect: {score}/{len(results)} | grounded evidence: "
          f"{sum(r['grounded'] for r in results)}/{len(results)}")
    out = Path("results")
    out.mkdir(exist_ok=True)
    suffix = f"-{args.fault}" if args.fault else ""
    (out / f"{args.prompt}{suffix}.json").write_text(
        json.dumps({"model": MODEL, "results": results}, indent=2))


if __name__ == "__main__":
    main()
