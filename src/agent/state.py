from langgraph.graph import MessagesState


class AgentState(MessagesState):
    """Conversation state: the message list, with the add-messages reducer."""
