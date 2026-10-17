import pytest

from src.agent import config
from src.agent.models import create_model


def test_unknown_provider():
    with pytest.raises(ValueError, match='Unknown AGENT_PROVIDER'):
        create_model(provider='nope', model='x')


def test_model_is_required(monkeypatch):
    monkeypatch.setattr(config, 'MODEL', '')
    with pytest.raises(ValueError, match='Set AGENT_MODEL'):
        create_model(provider='openai', model='')


def test_openai(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    llm = create_model(provider='openai', model='test-model')
    assert type(llm).__name__ == 'ChatOpenAI'


def test_anthropic(monkeypatch):
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'test-key')
    llm = create_model(provider='anthropic', model='test-model')
    assert type(llm).__name__ == 'ChatAnthropic'
