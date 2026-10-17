# Environments

- Dev container: `.docker/Dockerfile` stage `img-dev` (python 3.13 + node 24, gitleaks, Claude Code, linters,
  pytest, requirements.txt). Service `agent_lab`, repo mounted at `/app`, port `2024` for Studio.
- Runtime image: stage `img-app`, only `src/` + sample data. Run with
  `docker compose -f .docker/docker-compose.yml --profile run run --rm agent`.
- Variables: see the README glossary. Only `.envs/config.env.example` is tracked.
- Provider: `AGENT_PROVIDER` (`openai` default, `anthropic`) + `AGENT_MODEL`; `create_model()` in
  `src/agent/models.py` imports only the selected SDK.
  Keys: `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`. Tests never call a provider.
