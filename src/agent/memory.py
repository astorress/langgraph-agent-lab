"""Inspect the agent's memory (the SQLite checkpoints) without a model.

    python3 -m src.agent.memory              # list threads
    python3 -m src.agent.memory <thread_id>  # show one conversation
"""
import sys

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)
from langgraph.checkpoint.sqlite import SqliteSaver

from src.agent import config


def _messages(checkpoint_tuple) -> list:
    return checkpoint_tuple.checkpoint['channel_values'].get('messages', [])


def list_threads(saver: SqliteSaver) -> list[tuple[str, int, int]]:
    """(thread_id, messages, checkpoints) for every thread, newest first."""
    latest = {}
    count = {}
    for item in saver.list(None):  # newest checkpoint first
        thread_id = item.config['configurable']['thread_id']
        latest.setdefault(thread_id, item)
        count[thread_id] = count.get(thread_id, 0) + 1
    return [(thread_id, len(_messages(item)), count[thread_id])
            for thread_id, item in latest.items()]


def describe(message) -> list[str]:
    """Human-readable lines for one message of the conversation."""
    if isinstance(message, HumanMessage):
        return [f'you> {message.text}']
    if isinstance(message, AIMessage):
        lines = [
            f"  [tool call] {call['name']}({call['args']})"
            for call in message.tool_calls
        ]
        if message.text:
            lines.append(f'agent> {message.text}')
        return lines
    if isinstance(message, ToolMessage):
        return [f'  [tool result] {message.content}']
    return [f'{message.type}> {message.content}']


def pending_approvals(checkpoint_tuple) -> list[dict]:
    """Interrupt requests waiting for an answer in the latest checkpoint."""
    return [
        interrupt.value
        for _, channel, interrupts in checkpoint_tuple.pending_writes or []
        if channel == '__interrupt__' for interrupt in interrupts
    ]


def show_thread(saver: SqliteSaver, thread_id: str) -> None:
    thread = {
        'configurable': {
            'thread_id': thread_id
        }
    }
    latest = saver.get_tuple(thread)
    if latest is None:
        print(f'No memory for thread {thread_id!r}.')
        return
    steps = sum(1 for _ in saver.list(thread))
    print(f'thread: {thread_id} · {len(_messages(latest))} messages · '
          f'{steps} checkpoints')
    for message in _messages(latest):
        for line in describe(message):
            print(line)
    for request in pending_approvals(latest):
        print(f"  [pending approval] {request['tool']}({request['args']})")


def main() -> None:
    with SqliteSaver.from_conn_string(str(config.CHECKPOINT_DB)) as saver:
        if len(sys.argv) > 1:
            show_thread(saver, sys.argv[1])
            return
        threads = list_threads(saver)
        if not threads:
            print(f'No threads in {config.CHECKPOINT_DB}.')
        for thread_id, messages, checkpoints in threads:
            print(f'{thread_id}  messages={messages}  '
                  f'checkpoints={checkpoints}')


if __name__ == '__main__':
    main()
