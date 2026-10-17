# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

- New: ReAct agent with LangGraph `StateGraph` (`src/agent/`) and a provider switch (`AGENT_PROVIDER`: OpenAI or Anthropic, `src/agent/models.py`), with `calculator`, `summarize_readings` and `save_note` tools
- New: human-in-the-loop approval (`interrupt`) before sensitive tools, and SQLite checkpointer for memory between runs
- New: CLI (`npm run agent`) and LangGraph Studio (`npm run studio`, `langgraph.json`)
- New: pytest suite with a fake chat model (no network, no API key)
- New: dev container and multi-stage Docker (`img-dev`, `img-app`), prettier, eslint, yapf, isort, pylint, cspell, markdownlint
- New: gitleaks in the image, `npm run secrets` and a pre-commit hook
- New: `docs/architecture.drawio` (Architecture and Agent graph pages) and `docs/agent.md` explaining how the agent works
- New: `CLAUDE.md` and `.claude/` rules and skill
- New: example questions in `docs/agent.md` (linked from the README) and `tests/test_flows.py` covering the calculator, dataset, combined, human-in-the-loop, memory and no-matching-tool flows
- Docs: LangGraph Studio requires a free LangSmith account and API key (README, `docs/agent.md`, `config.env.example`)
- New: `npm run memory` (`src/agent/memory.py`) to list threads and read a conversation, with its pending approval, from the SQLite checkpoints; documented in `docs/agent.md`
