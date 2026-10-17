import ast
import csv
import operator
from statistics import mean

from langchain_core.tools import tool

from src.agent import config

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}

# Tools that change something outside the conversation: the graph asks the
# user for approval (human-in-the-loop) before running them.
SENSITIVE_TOOLS = {'save_note'}


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.left),
                                         _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError('Unsupported expression')


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression such as '(2 + 3) * 4 ** 2'."""
    try:
        return str(_evaluate(ast.parse(expression, mode='eval').body))
    except (ValueError, SyntaxError, ZeroDivisionError) as error:
        return f'Error: {error}'


@tool
def summarize_readings(sensor: str) -> str:
    """Count, mean, min and max of the readings of one sensor
    (for example 'sensor-a' or 'sensor-b') in the sample dataset."""
    with open(config.DATA_DIR / 'sample_readings.csv',
              encoding='utf-8') as file:
        values = [
            float(row['value'])
            for row in csv.DictReader(file)
            if row['sensor'] == sensor
        ]
    if not values:
        return f'No readings for sensor {sensor!r}.'
    return (f'{sensor}: count={len(values)}, mean={mean(values):.2f}, '
            f'min={min(values):.2f}, max={max(values):.2f}')


@tool
def save_note(text: str) -> str:
    """Append a note to the local notes file. Requires user approval."""
    config.LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.LOCAL_DIR / 'notes.txt', 'a', encoding='utf-8') as file:
        file.write(text + '\n')
    return 'Note saved.'


TOOLS = [calculator, summarize_readings, save_note]
TOOLS_BY_NAME = {
    tool_.name: tool_
    for tool_ in TOOLS
}
