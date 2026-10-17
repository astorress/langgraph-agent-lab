import sys
import uuid

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from src.agent import config
from src.agent.graph import build_graph


def _show(update: dict) -> None:
    for message in update.get('messages', []):
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                print(f"  [tool call] {call['name']}({call['args']})")
            if message.text:
                print(f'agent> {message.text}')
        elif isinstance(message, ToolMessage):
            print(f'  [tool result] {message.content}')


def run_turn(graph, payload, thread: dict) -> None:
    """Stream one turn; ask for approval whenever the graph interrupts."""
    while payload is not None:
        resume = None
        for chunk in graph.stream(payload, thread, stream_mode='updates'):
            for node, update in chunk.items():
                if node == '__interrupt__':
                    request = update[0].value
                    answer = input(
                        f"  Approve {request['tool']}({request['args']})? "
                        '[y/N] ')
                    resume = Command(resume=answer.strip().lower() == 'y')
                else:
                    _show(update)
        payload = resume


def main() -> None:
    config.LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    thread = {
        'configurable': {
            'thread_id': sys.argv[1] if len(sys.argv) > 1 else str(uuid.uuid4())
        }
    }
    print(f"thread: {thread['configurable']['thread_id']} "
          '(pass it as argument to resume). Empty line to exit.')
    with SqliteSaver.from_conn_string(str(config.CHECKPOINT_DB)) as saver:
        graph = build_graph(checkpointer=saver)
        while True:
            try:
                text = input('you> ').strip()
            except EOFError:
                break
            if not text:
                break
            run_turn(graph, {
                'messages': [('user', text)]
            }, thread)


if __name__ == '__main__':
    main()
