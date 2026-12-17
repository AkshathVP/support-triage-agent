# Support Triage Agent

An LLM-powered troubleshooting agent designed to investigate failures in an insurance-claim service using read-only tools to examine application logs, source code, configuration files, SQL queries, database schemas, and dependencies.

### Key Features
- **Automated Root Cause Analysis:** Identifies underlying causes of service failures by investigating multiple technical sources.
- **Multi-Source Investigation:** Uses read-only tools to inspect logs, source code, configurations, SQL, database schemas, and dependencies.
- **Fault Detection & Evaluation:** Includes 15 planted faults spanning configuration, requests, application code, schemas, data, and dependencies.
- **Evidence-Based Reasoning:** Validates quoted evidence against actual tool outputs to prevent fabricated findings.
- **Prompt Version Comparison:** Implements two prompt versions (V1 and V2) to evaluate improvements in agent investigation and diagnostic performance.

### Evaluation
- Fault category identification.
- Faulty file identification.
- Evidence-grounded root cause reporting.
- Before-and-after comparison of prompt versions.


