from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from src.agent import memory
from src.agent.graph import build_graph
from tests.conftest import FakeToolModel, tool_call


def _run(saver, script, text, thread_id):
    graph = build_graph(model=FakeToolModel(script=script), checkpointer=saver)
    graph.invoke({
        'messages': [('user', text)]
    }, {
        'configurable': {
            'thread_id': thread_id
        }
    })


def test_list_threads_counts_messages(tmp_path):
    with SqliteSaver.from_conn_string(str(tmp_path / 'db.sqlite')) as saver:
        _run(saver, [AIMessage('hi')], 'hello', 'one')
        _run(saver, [AIMessage('a')], 'x', 'two')
        threads = {
            name: msgs
            for name, msgs, _ in memory.list_threads(saver)
        }
    assert threads == {
        'one': 2,
        'two': 2
    }


def test_show_thread_prints_the_conversation(tmp_path, capsys):
    with SqliteSaver.from_conn_string(str(tmp_path / 'db.sqlite')) as saver:
        _run(saver, [
            tool_call('calculator', {
                'expression': '6 * 7'
            }),
            AIMessage('42'),
        ], 'six times seven?', 'calc')
        memory.show_thread(saver, 'calc')
    output = capsys.readouterr().out
    assert 'you> six times seven?' in output
    assert "[tool call] calculator({'expression': '6 * 7'})" in output
    assert '[tool result] 42' in output
    assert 'agent> 42' in output
    assert 'pending approval' not in output


def test_show_thread_reports_a_pending_approval(tmp_path, local_dir, capsys):
    with SqliteSaver.from_conn_string(str(tmp_path / 'db.sqlite')) as saver:
        _run(saver, [tool_call('save_note', {
            'text': 'later'
        })], 'save it', 'wait')
        memory.show_thread(saver, 'wait')
    assert "[pending approval] save_note({'text': 'later'})" in (
        capsys.readouterr().out)
    assert not (local_dir / 'notes.txt').exists()


def test_show_unknown_thread(tmp_path, capsys):
    with SqliteSaver.from_conn_string(str(tmp_path / 'db.sqlite')) as saver:
        memory.show_thread(saver, 'nope')
    assert "No memory for thread 'nope'" in capsys.readouterr().out
