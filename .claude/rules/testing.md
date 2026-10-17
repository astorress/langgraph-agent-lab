# Testing

- `npm test` runs pytest with coverage (`pytest.ini`).
- The model is replaced by `FakeToolModel`, which replays scripted `AIMessage`s; `tool_call()` builds a
  tool-calling message. The `local_dir` fixture redirects file writes to a temp folder.
- Human-in-the-loop is tested with `MemorySaver`: first `invoke` stops at the interrupt, then
  `invoke(Command(resume=...))`.
