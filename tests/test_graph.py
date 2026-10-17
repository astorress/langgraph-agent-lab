from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from src.agent.graph import build_graph
from tests.conftest import FakeToolModel, tool_call

THREAD = {
    'configurable': {
        'thread_id': 't1'
    }
}


def _graph(script):
    return build_graph(model=FakeToolModel(script=script),
                       checkpointer=MemorySaver())


def test_answers_without_tools():
    graph = _graph([AIMessage('hi')])
    result = graph.invoke({
        'messages': [('user', 'hello')]
    }, THREAD)
    assert result['messages'][-1].content == 'hi'


def test_runs_tool_and_answers():
    graph = _graph([
        tool_call('calculator', {
            'expression': '6 * 7'
        }),
        AIMessage('42'),
    ])
    result = graph.invoke({
        'messages': [('user', '6 * 7?')]
    }, THREAD)
    tool_messages = [
        m for m in result['messages'] if isinstance(m, ToolMessage)
    ]
    assert tool_messages[0].content == '42'
    assert result['messages'][-1].content == '42'


def test_sensitive_tool_waits_for_approval(local_dir):
    graph = _graph([
        tool_call('save_note', {
            'text': 'remember'
        }),
        AIMessage('saved'),
    ])
    graph.invoke({
        'messages': [('user', 'save it')]
    }, THREAD)
    assert graph.get_state(THREAD).next == ('tools', )
    assert not (local_dir / 'notes.txt').exists()

    result = graph.invoke(Command(resume=True), THREAD)
    assert (local_dir / 'notes.txt').read_text() == 'remember\n'
    assert result['messages'][-1].content == 'saved'


def test_sensitive_tool_rejected(local_dir):
    graph = _graph([
        tool_call('save_note', {
            'text': 'remember'
        }),
        AIMessage('ok, not saved'),
    ])
    graph.invoke({
        'messages': [('user', 'save it')]
    }, THREAD)
    graph.invoke(Command(resume=False), THREAD)
    assert not (local_dir / 'notes.txt').exists()
