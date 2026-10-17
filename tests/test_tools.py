from src.agent.tools import (
    calculator,
    save_note,
    summarize_readings,
)


def test_calculator_evaluates_expression():
    assert calculator.invoke({
        'expression': '(2 + 3) * 4 ** 2'
    }) == '80'


def test_calculator_rejects_code():
    result = calculator.invoke({
        'expression': '__import__("os")'
    })
    assert result.startswith('Error')


def test_calculator_handles_zero_division():
    assert calculator.invoke({
        'expression': '1 / 0'
    }).startswith('Error')


def test_summarize_readings_known_sensor():
    result = summarize_readings.invoke({
        'sensor': 'sensor-a'
    })
    assert result.startswith('sensor-a: count=24')


def test_summarize_readings_unknown_sensor():
    result = summarize_readings.invoke({
        'sensor': 'nope'
    })
    assert 'No readings' in result


def test_save_note_appends(local_dir):
    save_note.invoke({
        'text': 'hello'
    })
    assert (local_dir / 'notes.txt').read_text() == 'hello\n'
