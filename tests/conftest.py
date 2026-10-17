import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from src.agent import config


class FakeToolModel(BaseChatModel):  # pylint: disable=abstract-method
    """Replays scripted AIMessages one per call (no network, no API key)."""

    script: list
    cursor: int = 0

    @property
    def _llm_type(self) -> str:
        return 'fake-tool-model'

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        message = self.script[self.cursor]
        self.cursor += 1
        return ChatResult(generations=[ChatGeneration(message=message)])


def tool_call(name: str, args: dict, call_id: str = 'call-1') -> AIMessage:
    return AIMessage(
        content='',
        tool_calls=[{
            'name': name,
            'args': args,
            'id': call_id,
        }],
    )


@pytest.fixture
def local_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'LOCAL_DIR', tmp_path)
    return tmp_path
