from typing import TypedDict, List, Dict
from langgraph.graph import StateGraph, END
from .interviewer import interviewer_brain
from .analyst import analyst_brain

class GDState(TypedDict):
    topic_id: str
    history: List[Dict[str, str]]
    last_user_message: str
    current_persona: str
    analysis: Dict
    next_action: str
    counter: int

async def analyst_node(state: GDState):
    """Brain B: Evaluates the user's last message."""
    analysis = await analyst_brain.analyze_participation(
        state["topic_id"], 
        state["last_user_message"], 
        state["history"]
    )
    return {"analysis": analysis}

async def interviewer_node(state: GDState):
    """Brain A: Generates the next response based on analysis."""
    response = await interviewer_brain.generate_response(
        state["topic_id"],
        state["last_user_message"],
        state["history"],
        state["analysis"]
    )
    return {
        "history": state["history"] + [{"role": "ai", "content": response}],
        "next_action": "listen"
    }

def should_continue(state: GDState):
    """Decides if the GD should end or continue."""
    if state["counter"] > 10: # Max 10 turns
        return "evaluate"
    return "interviewer"

# Build the Graph
workflow = StateGraph(GDState)

# Add Nodes
workflow.add_node("analyst", analyst_node)
workflow.add_node("interviewer", interviewer_node)

# Set Entry Point
workflow.set_entry_point("analyst")

# Add Edges
workflow.add_edge("analyst", "interviewer")
workflow.add_edge("interviewer", END)

# Compile
gd_graph = workflow.compile()
