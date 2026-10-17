# CLAUDE.md — langgraph-agent-lab

## What this repository is

A **personal** lab to learn LangChain and LangGraph: a ReAct agent (OpenAI / Anthropic, chosen with `AGENT_PROVIDER`) built with a hand-written
`StateGraph`, tools, human-in-the-loop and persistent memory, developed and run inside Docker. It is not
related to any employer or company project: never add company names, internal URLs, accounts or data.

## Rules

- **Never write credentials** (API keys, tokens) in code, docs, tests, Dockerfiles or examples. Keys come
  only from `.envs/config.env` (git-ignored). `config.env.example` has empty values.
- Before finishing any change run: `npm run format`, `npm run lint`, `npm test` and `npm run secrets`
  (gitleaks must report no leaks).
- Claude never runs `git push` nor changes remote state; give the command and let the owner run it.
- Tests must not call the network: inject `FakeToolModel` (`tests/conftest.py`) into `build_graph`.
- Keep `docs/architecture.drawio` and `docs/agent.md` in sync when the graph, tools, providers or Docker setup change.
- Update `changelog.md` under _Unreleased_ for every user-visible change.

## Structure

```text
.devcontainer.json, .docker/   # dev container (img-dev) and slim runtime image (img-app)
.envs/                         # config.env (git-ignored) + config.env.example
src/agent/                     # config, models, state, tools, graph, main (CLI), memory (inspect checkpoints), studio (langgraph dev)
tests/                         # pytest with a fake chat model
data/sample_readings.csv       # synthetic dataset for the summarize_readings tool
docs/                          # architecture.drawio (2 pages) + agent.md (how it works)
```

More detail: [`.claude/rules/`](.claude/rules/). Human-facing procedures live in [`README.md`](README.md).
