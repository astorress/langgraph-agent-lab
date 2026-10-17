"""Entry point for `langgraph dev` (see langgraph.json).

Studio provides its own persistence, so no checkpointer is attached here.
"""
from src.agent.graph import build_graph

graph = build_graph()
