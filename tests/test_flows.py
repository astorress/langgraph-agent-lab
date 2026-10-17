"""End-to-end flows of the agent, one per example in docs/agent.md."""
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from src.agent.graph import build_graph
from tests.conftest import FakeToolModel, tool_call

THREAD = {
    'configurable': {
        'thread_id': 'flow'
    }
}


def _graph(script, checkpointer=None):
    return build_graph(model=FakeToolModel(script=script),
                       checkpointer=checkpointer or MemorySaver())


def _ask(graph, text):
    return graph.invoke({
        'messages': [('user', text)]
    }, THREAD)


def _tool_results(result):
    return [m.content for m in result['messages'] if isinstance(m, ToolMessage)]


def _multi_call(*calls) -> AIMessage:
    """One AIMessage that asks for several tools at once."""
    return AIMessage(content='',
                     tool_calls=[{
                         'name': name,
                         'args': args,
                         'id': f'call-{index}'
                     } for index, (name, args) in enumerate(calls)])


# --- Calculator ---------------------------------------------------------


def test_calculator_chained_operations():
    graph = _graph([
        tool_call('calculator', {
            'expression': '1500 * 780'
        }, 'c1'),
        tool_call('calculator', {
            'expression': '1170000 * 1.19'
        }, 'c2'),
        AIMessage('1392300.0'),
    ])
    result = _ask(graph, '1500 kWh at 780 plus 19% VAT?')
    assert _tool_results(result) == ['1170000', '1392300.0']
    assert result['messages'][-1].content == '1392300.0'


def test_calculator_error_is_returned_to_the_model():
    graph = _graph([
        tool_call('calculator', {
            'expression': '10 / 0'
        }),
        AIMessage('Cannot divide by zero.'),
    ])
    result = _ask(graph, '10 / 0?')
    assert _tool_results(result)[0].startswith('Error')
    assert result['messages'][-1].content == 'Cannot divide by zero.'


# --- Readings dataset ---------------------------------------------------


def test_summarize_known_sensor():
    graph = _graph([
        tool_call('summarize_readings', {
            'sensor': 'sensor-a'
        }),
        AIMessage('done'),
    ])
    result = _ask(graph, 'Summary of sensor-a')
    assert _tool_results(result) == [
        'sensor-a: count=24, mean=19.01, min=15.37, max=24.76'
    ]


def test_compare_two_sensors_with_parallel_tool_calls():
    graph = _graph([
        _multi_call(('summarize_readings', {
            'sensor': 'sensor-a'
        }), ('summarize_readings', {
            'sensor': 'sensor-b'
        })),
        AIMessage('sensor-b has the highest mean'),
    ])
    result = _ask(graph, 'Which sensor has the highest mean?')
    results = _tool_results(result)
    assert len(results) == 2
    assert 'mean=19.01' in results[0]
    assert 'mean=34.38' in results[1]


def test_summarize_unknown_sensor():
    graph = _graph([
        tool_call('summarize_readings', {
            'sensor': 'sensor-z'
        }),
        AIMessage('There is no sensor-z.'),
    ])
    result = _ask(graph, 'Summarize sensor-z')
    assert "No readings for sensor 'sensor-z'" in _tool_results(result)[0]


# --- Combined: several ReAct iterations ---------------------------------


def test_summarize_then_calculate():
    graph = _graph([
        _multi_call(('summarize_readings', {
            'sensor': 'sensor-a'
        }), ('summarize_readings', {
            'sensor': 'sensor-b'
        })),
        tool_call('calculator', {
            'expression': '24.76 - 30.6'
        }),
        AIMessage('-5.84'),
    ])
    result = _ask(graph, 'max of sensor-a minus min of sensor-b')
    kinds = [m.name for m in result['messages'] if isinstance(m, ToolMessage)]
    assert kinds == ['summarize_readings', 'summarize_readings', 'calculator']
    assert _tool_results(result)[-1] == '-5.84'


# --- Human-in-the-loop --------------------------------------------------


def test_note_after_a_safe_tool_pauses_only_on_the_sensitive_one(local_dir):
    graph = _graph([
        tool_call('summarize_readings', {
            'sensor': 'sensor-a'
        }, 'c1'),
        tool_call('save_note', {
            'text': 'sensor-a ok'
        }, 'c2'),
        AIMessage('saved'),
    ])
    _ask(graph, 'Summarize sensor-a and save it as a note')
    state = graph.get_state(THREAD)
    assert state.next == ('tools', )
    assert state.tasks[0].interrupts[0].value == {
        'tool': 'save_note',
        'args': {
            'text': 'sensor-a ok'
        },
    }
    assert not (local_dir / 'notes.txt').exists()

    graph.invoke(Command(resume=True), THREAD)
    assert (local_dir / 'notes.txt').read_text() == 'sensor-a ok\n'


def test_rejected_note_tells_the_model(local_dir):
    graph = _graph([
        tool_call('save_note', {
            'text': 'secret'
        }),
        AIMessage('I did not save it.'),
    ])
    _ask(graph, 'save a note')
    result = graph.invoke(Command(resume=False), THREAD)
    assert _tool_results(result) == ['Rejected by the user.']
    assert result['messages'][-1].content == 'I did not save it.'
    assert not (local_dir / 'notes.txt').exists()


def test_pending_approval_survives_a_new_graph(local_dir):
    saver = MemorySaver()
    first = _graph([tool_call('save_note', {
        'text': 'later'
    })], saver)
    _ask(first, 'save a note')

    second = _graph([AIMessage('saved')], saver)
    result = second.invoke(Command(resume=True), THREAD)
    assert (local_dir / 'notes.txt').read_text() == 'later\n'
    assert result['messages'][-1].content == 'saved'


# --- Persistent memory --------------------------------------------------


def test_memory_between_runs_with_sqlite(tmp_path):
    db = str(tmp_path / 'checkpoints.sqlite')
    with SqliteSaver.from_conn_string(db) as saver:
        _ask(_graph([AIMessage('Nice to meet you, Sebastian.')], saver),
             'My name is Sebastian')

    with SqliteSaver.from_conn_string(db) as saver:
        result = _ask(_graph([AIMessage('Your name is Sebastian.')], saver),
                      'What is my name?')
    humans = [
        m.content for m in result['messages'] if isinstance(m, HumanMessage)
    ]
    assert humans == ['My name is Sebastian', 'What is my name?']
    assert result['messages'][-1].content == 'Your name is Sebastian.'


def test_threads_do_not_share_memory():
    saver = MemorySaver()
    graph = _graph([AIMessage('one'), AIMessage('two')], saver)
    graph.invoke({
        'messages': [('user', 'a')]
    }, {
        'configurable': {
            'thread_id': 't-a'
        }
    })
    other = graph.invoke({
        'messages': [('user', 'b')]
    }, {
        'configurable': {
            'thread_id': 't-b'
        }
    })
    assert len(other['messages']) == 2


# --- Limits: no tool fits -----------------------------------------------


def test_request_without_a_matching_tool_is_answered_directly(local_dir):
    graph = _graph([AIMessage('I have no weather tool.')])
    result = _ask(graph, 'What is the weather in Bogota?')
    assert _tool_results(result) == []
    assert result['messages'][-1].content == 'I have no weather tool.'
    assert not (local_dir / 'notes.txt').exists()
