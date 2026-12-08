
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from coding_agent.explorer.tools import create_explorer_tools

from coding_agent.implementation.state import ImplementationState
from coding_agent.implementation.tools import (
    create_implementation_tools,
)
from coding_agent.implementation.change_tracker import (
    ChangeTracker,
)
from coding_agent.implementation.nodes import (
    prepare_step_node,
    create_implementation_agent_node,
    route_after_agent,
    record_tool_iteration_node,
    capture_changes_node,
    evaluate_step_node,
    prepare_step_retry_node,
    route_after_evaluation,
    advance_step_node,
    route_after_advance,
    fail_step_node,
    iteration_limit_node,
    finish_implementation_node,
)


def build_implementation_graph(
    project_path: str,
    tracker: ChangeTracker,
    max_tool_iterations: int = 8,
):
    # Exploration tools let the agent inspect the codebase.
    explorer_tools = create_explorer_tools(project_path)

    # Modification tools let the agent implement the plan.
    implementation_tools = create_implementation_tools(
        project_path,
        tracker,
    )

    tools = explorer_tools + implementation_tools

    graph = StateGraph(ImplementationState)

    graph.add_node(
        "prepare_step",
        prepare_step_node,
    )

    graph.add_node(
        "implementation_agent",
        create_implementation_agent_node(tools),
    )

    graph.add_node(
        "record_tool_iteration",
        record_tool_iteration_node,
    )

    graph.add_node(
        "tools",
        ToolNode(tools),
    )

    graph.add_node(
        "capture_changes",
        lambda state: capture_changes_node(
            state,
            tracker,
        ),
    )

    graph.add_node(
        "evaluate_step",
        evaluate_step_node,
    )

    graph.add_node(
        "prepare_step_retry",
        prepare_step_retry_node,
    )

    graph.add_node(
        "advance_step",
        advance_step_node,
    )

    graph.add_node(
        "fail_step",
        fail_step_node,
    )

    graph.add_node(
        "iteration_limit",
        iteration_limit_node,
    )

    graph.add_node(
        "finish",
        finish_implementation_node,
    )

    # Entry point.
    graph.add_edge(START, "prepare_step")

    # Prepare step -> agent.
    graph.add_edge(
        "prepare_step",
        "implementation_agent",
    )

    # Agent routing.
    graph.add_conditional_edges(
        "implementation_agent",
        route_after_agent,
        {
            "tools": "record_tool_iteration",
            "evaluate": "evaluate_step",
            "limit_reached": "iteration_limit",
            "fail": "fail_step",
        },
    )

    # Execute tools and capture changes.
    graph.add_edge(
        "record_tool_iteration",
        "tools",
    )

    graph.add_edge(
        "tools",
        "capture_changes",
    )

    graph.add_edge(
        "capture_changes",
        "implementation_agent",
    )

    # Evaluate the current step.
    graph.add_conditional_edges(
        "evaluate_step",
        route_after_evaluation,
        {
            "advance": "advance_step",
            "retry": "prepare_step_retry",
            "fail": "fail_step",
        },
    )

    graph.add_edge("prepare_step_retry", "implementation_agent")

    # Decide whether another step remains.
    graph.add_conditional_edges(
        "advance_step",
        route_after_advance,
        {
            "next_step": "prepare_step",
            "finish": "finish",
        },
    )

    graph.add_edge("fail_step", END)
    graph.add_edge("iteration_limit", END)
    graph.add_edge("finish", END)

    return graph.compile()
