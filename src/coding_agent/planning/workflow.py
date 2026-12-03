
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from coding_agent.planning.state import PlanningState
from coding_agent.planning.nodes import (
    create_planning_agent_node,
    generate_plan_node,
    validate_plan_node,
)
from coding_agent.explorer.tools import create_explorer_tools


def build_planning_graph(project_path: str):

    tools = create_explorer_tools(project_path)

    graph = StateGraph(PlanningState)

    graph.add_node(
        "planning_agent",
        create_planning_agent_node(tools),
    )

    graph.add_node(
        "tools",
        ToolNode(tools),
    )

    graph.add_node(
        "generate_plan",
        generate_plan_node,
    )

    graph.add_node(
        "validate_plan",
        validate_plan_node,
    )

    graph.add_edge(START, "planning_agent")

    graph.add_conditional_edges(
        "planning_agent",
        tools_condition,
        {
            "tools": "tools",
            END: "generate_plan",
        },
    )

    graph.add_edge("tools", "planning_agent")

    graph.add_edge("generate_plan", "validate_plan")

    graph.add_edge("validate_plan", END)

    return graph.compile()
