# Architecture

`build_graph(model, checkpointer)` in `src/agent/graph.py` compiles a `StateGraph(AgentState)`:

```text
START -> agent -> tools_condition -> tools -> agent ... -> END
```

- `agent`: calls the chat model (bound to `TOOLS`) with the system prompt + messages.
- `tools`: runs each tool call. Names in `SENSITIVE_TOOLS` (`src/agent/tools.py`) call `interrupt(...)` first;
  the caller resumes with `Command(resume=True|False)`. On resume the node re-runs from the top, so tools
  before the interrupt must be idempotent.
- `main.py` (CLI) uses `SqliteSaver` (`data/local/checkpoints.sqlite`); `studio.py` has no checkpointer
  because `langgraph dev` provides persistence.
- To add a tool: write it in `tools.py`, add it to `TOOLS`, add it to `SENSITIVE_TOOLS` if it has side
  effects, and cover it in `tests/test_tools.py`.
