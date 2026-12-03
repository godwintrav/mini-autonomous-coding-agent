
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from coding_agent.planning.state import PlanningState
from coding_agent.explorer.tools import create_explorer_tools

from coding_agent.planning.nodes import (
    create_planning_agent_node,
    capture_research_report_node,
    generate_plan_node,
    validate_plan_node,
    revise_plan_node,
)

def route_after_research(state: dict) -> str:
    last_message = state["messages"][-1]

    if not last_message.tool_calls:
        return "capture_research_report"

    if (
        state["research_iterations"]
        >= state["max_research_iterations"]
    ):
        return "capture_research_report"

    return "tools"

def route_after_validation(state: dict) -> str:
    validation = state["validation"]

    # A structurally valid plan can finish here.
    # Open questions will be reported to the user.
    if validation["is_valid"]:
        return END

    revision_count = state.get("revision_count", 0)
    max_revisions = state.get("max_revisions", 2)

    # Stop if we've exhausted the revision attempts.
    if revision_count >= max_revisions:
        return END

    return "revise_plan"


def build_planning_graph(project_path: str):
    tools = create_explorer_tools(project_path)

    graph = StateGraph(PlanningState)

    graph.add_node(
        "planning_agent",
        create_planning_agent_node(tools)
    )

    graph.add_node("tools", ToolNode(tools))

    graph.add_node(
        "capture_research_report",
        capture_research_report_node
    )

    graph.add_node("generate_plan", generate_plan_node)

    graph.add_node("validate_plan", validate_plan_node)

    graph.add_node("revise_plan", revise_plan_node)

    # Research phase
    graph.add_edge(START, "planning_agent")

    graph.add_conditional_edges(
        "planning_agent",
        tools_condition,
        {
            "tools": "tools",
            END: "capture_research_report",
        },
    )

    graph.add_conditional_edges(
    "planning_agent",
    route_after_research,
    {
        "tools": "tools",
        "capture_research_report": "capture_research_report",
    },
)

    graph.add_edge("tools", "planning_agent")

    # Plan generation and validation
    graph.add_edge(
        "capture_research_report",
        "generate_plan"
    )

    graph.add_edge("generate_plan", "validate_plan")

    # Validation and revision loop
    graph.add_conditional_edges(
        "validate_plan",
        route_after_validation,
        {
            "revise_plan": "revise_plan",
            END: END,
        },
    )

    graph.add_edge("revise_plan", "validate_plan")

    return graph.compile()
