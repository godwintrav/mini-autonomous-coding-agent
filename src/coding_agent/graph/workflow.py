
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from coding_agent.graph.state import ExplorerState
from coding_agent.graph.nodes import create_agent_node
from coding_agent.explorer.tools import create_explorer_tools


def build_explorer_graph(project_path: str):

    tools = create_explorer_tools(project_path)

    graph = StateGraph(ExplorerState)

    graph.add_node(
        "agent",
        create_agent_node(tools),
    )

    graph.add_node(
        "tools",
        ToolNode(tools),
    )

    graph.add_edge(START, "agent")

    graph.add_conditional_edges(
        "agent",
        tools_condition,
        {
            "tools": "tools",
            END: END,
        },
    )

    graph.add_edge("tools", "agent")

    return graph.compile()
