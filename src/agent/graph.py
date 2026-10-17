from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import (
    END,
    START,
    StateGraph,
)
from langgraph.prebuilt import tools_condition
from langgraph.types import interrupt

from src.agent import config
from src.agent.models import create_model
from src.agent.state import AgentState
from src.agent.tools import (
    SENSITIVE_TOOLS,
    TOOLS,
    TOOLS_BY_NAME,
)


def build_graph(model: BaseChatModel | None = None,
                checkpointer: BaseCheckpointSaver | None = None):
    """ReAct loop: agent -> (tool calls?) -> tools -> agent -> ... -> END.

    `model` can be injected (tests use a fake); by default it comes from
    AGENT_PROVIDER / AGENT_MODEL (see models.py).
    """
    llm = (model or create_model()).bind_tools(TOOLS)

    def agent(state: AgentState) -> dict:
        response = llm.invoke(
            [SystemMessage(config.SYSTEM_PROMPT), *state['messages']])
        return {
            'messages': [response]
        }

    def tools(state: AgentState) -> dict:
        # On resume LangGraph re-runs this node from the top, so the tools
        # ahead of an interrupt must be safe to repeat.
        results = []
        for call in state['messages'][-1].tool_calls:
            if call['name'] in SENSITIVE_TOOLS:
                approved = interrupt({
                    'tool': call['name'],
                    'args': call['args'],
                })
                if not approved:
                    results.append(
                        ToolMessage('Rejected by the user.',
                                    tool_call_id=call['id'],
                                    name=call['name']))
                    continue
            results.append(TOOLS_BY_NAME[call['name']].invoke(call))
        return {
            'messages': results
        }

    builder = StateGraph(AgentState)
    builder.add_node('agent', agent)
    builder.add_node('tools', tools)
    builder.add_edge(START, 'agent')
    builder.add_conditional_edges('agent', tools_condition, {
        'tools': 'tools',
        END: END,
    })
    builder.add_edge('tools', 'agent')
    return builder.compile(checkpointer=checkpointer)
