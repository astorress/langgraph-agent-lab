---
name: run-tests
description: Run the full local quality gate (format check, lint, tests, secret scan) of langgraph-agent-lab.
---

Run, in this order, inside the dev container, and report any failure with its output:

1. `npm run format:check`
2. `npm run lint`
3. `npm test`
4. `npm run secrets` (gitleaks must find no leaks)
