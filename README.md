# README

- [README](#readme)
  - [Summary](#summary)
  - [Setup](#setup)
    - [Development container](#development-container)
    - [Environment variables](#environment-variables)
    - [Run the agent](#run-the-agent)
    - [Example questions](#example-questions)
    - [Inspect the memory](#inspect-the-memory)
    - [LangGraph Studio](#langgraph-studio)
    - [Tests and quality checks](#tests-and-quality-checks)
  - [Contribution guidelines](#contribution-guidelines)
  - [Glossary](#glossary)

---

## Summary

Personal lab to learn [LangChain](https://python.langchain.com/) and [LangGraph](https://langchain-ai.github.io/langgraph/). It contains a ReAct agent built by hand with a `StateGraph` (LLM node, conditional edge, tools node) with a configurable provider (OpenAI or Anthropic), with:

- three example tools: `calculator`, `summarize_readings` (a synthetic CSV) and `save_note`;
- human-in-the-loop: `save_note` pauses the graph with `interrupt` until the user approves;
- persistent memory between runs with a SQLite checkpointer;
- LangGraph Studio support (`langgraph dev`; needs a free LangSmith account and API key, see [LangGraph Studio](#langgraph-studio));
- tests with a fake model: no network and no API key needed.

Everything runs in Docker. How it works: [`docs/agent.md`](docs/agent.md) and the draw.io diagram [`docs/architecture.drawio`](docs/architecture.drawio) (pages _Architecture_ and _Agent graph_).

---

## Setup

### Development container

1. Install the `ms-vscode-remote.remote-containers` extension.
2. Open this folder in Visual Studio Code and accept _Reopen in Container_.

Without VS Code: `docker compose -f .docker/docker-compose.yml up -d --build agent_lab` and then `docker exec -it LangGraphAgentLab bash`.

### Environment variables

Copy `.envs/config.env.example` to `.envs/config.env` and choose `AGENT_PROVIDER` and `AGENT_MODEL` and set that provider's credentials. The `.envs/` folder is git-ignored (only the example is tracked). Variables are described in the [Glossary](#glossary).

### Run the agent

From the dev container:

```bash
npm run agent                 # new thread
python3 -m src.agent.main <thread_id>   # resume a previous thread
```

Or the slim runtime image (no dev tools):

```bash
docker compose -f .docker/docker-compose.yml --profile run run --rm agent
```

### Example questions

Ready-to-try questions (calculator, CSV readings, human-in-the-loop, memory and limits) are in [`docs/agent.md`](docs/agent.md#ejemplos-para-preguntar). Each flow is covered by a test in [`tests/test_flows.py`](tests/test_flows.py).

### Inspect the memory

```bash
npm run memory               # list threads in data/local/checkpoints.sqlite
npm run memory <thread_id>   # show one conversation and any pending approval
```

More (raw SQLite, notes file, reset) in [`docs/agent.md`](docs/agent.md#revisar-la-memoria-a-mano).

### LangGraph Studio

**Requires a LangSmith account and API key** (both free): the Studio UI is hosted at `smith.langchain.com` and, per the [official docs](https://docs.langchain.com/oss/python/langgraph/studio), "Studio requires a LangSmith API key to connect your local agent". The CLI (`npm run agent`) does not need either.

1. Sign up at [smith.langchain.com](https://smith.langchain.com) and create an API key.
2. Put it in `.envs/config.env` as `LANGSMITH_API_KEY`. Keep `LANGSMITH_TRACING=false`: the docs say that with tracing disabled no data leaves your local server.
3. Run, inside the dev container:

```bash
npm run studio
```

Port `2024` is forwarded to the host. Open `https://smith.langchain.com/studio/?baseUrl=http://localhost:2024` (the URL printed in the terminal uses `0.0.0.0`, which browsers often block). Safari blocks `localhost` connections to Studio: use Chrome, or `langgraph dev --tunnel` (a public tunnel while it runs).

### Tests and quality checks

```bash
npm test             # pytest + coverage
npm run format       # prettier + yapf + isort
npm run lint         # pylint + eslint
npm run spell        # cspell on md/yml
npm run secrets      # gitleaks
```

---

## Contribution guidelines

- Never commit credentials: keys live only in `.envs/config.env`. Run `npm run secrets` before pushing (the `.pre-commit-config.yaml` hook does it on every commit: `pre-commit install`).
- Run `npm run format`, `npm run lint` and `npm test` before considering a change done.
- Update `changelog.md` under _Unreleased_.

---

## Glossary

| Variable            | Description                                             | Default  |
| ------------------- | ------------------------------------------------------- | -------- |
| `AGENT_PROVIDER`    | `openai` or `anthropic`                                 | `openai` |
| `AGENT_MODEL`       | Model / inference profile ID of the provider (required) | -        |
| `OPENAI_API_KEY`    | OpenAI key (provider `openai`)                          | -        |
| `ANTHROPIC_API_KEY` | Anthropic key (provider `anthropic`)                    | -        |
| `AGENT_DATA_DIR`    | Folder with `sample_readings.csv` and `local/`          | `./data` |
| `LANGSMITH_TRACING` | `true` to send traces to LangSmith (optional)           | `false`  |
| `LANGSMITH_API_KEY` | LangSmith key: required for Studio, optional otherwise  | -        |
| `LANGSMITH_PROJECT` | LangSmith project name                                  | -        |
