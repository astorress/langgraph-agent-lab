from langchain_core.language_models import BaseChatModel

from src.agent import config

PROVIDERS = ('openai', 'anthropic')


def create_model(provider: str | None = None,
                 model: str | None = None) -> BaseChatModel:
    """Chat model for AGENT_PROVIDER / AGENT_MODEL (or the given arguments).

    - openai: OPENAI_API_KEY.
    - anthropic: ANTHROPIC_API_KEY.
    """
    provider = provider or config.PROVIDER
    model = model or config.MODEL
    if provider not in PROVIDERS:
        raise ValueError(
            f'Unknown AGENT_PROVIDER {provider!r}, use one of {PROVIDERS}')
    if not model:
        raise ValueError(f'Set AGENT_MODEL for provider {provider!r}')

    # Imports are lazy: only the selected provider's SDK is loaded.
    if provider == 'openai':
        from langchain_openai import ChatOpenAI

        # Newer OpenAI models only accept function tools on the Responses API.
        return ChatOpenAI(model=model, use_responses_api=True)
    from langchain_anthropic import ChatAnthropic
    return ChatAnthropic(model=model)
