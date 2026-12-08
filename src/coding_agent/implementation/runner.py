
from pathlib import Path

from coding_agent.implementation.change_tracker import ChangeTracker
from coding_agent.implementation.workflow import (
    build_implementation_graph,
)


def run_implementation(
    project_path: str,
    task: str,
    plan: dict,
    validation: dict,
    approved: bool,
    max_tool_iterations: int = 8,
    max_step_retries: int = 2,
):
    """
    Execute an approved implementation plan.

    The caller must provide:
    - A valid implementation plan.
    - A successful planning validation result.
    - Explicit user approval.
    """

    if not approved:
        raise PermissionError(
            "Implementation requires explicit user approval."
        )

    if validation.get("is_valid") is not True:
        raise ValueError(
            "The implementation plan has not passed validation."
        )

    if validation.get("ready_for_implementation") is not True:
        raise ValueError(
            "The plan is not ready for implementation. "
            "Resolve its open questions first."
        )

    steps = plan.get("implementation_steps", [])

    if not steps:
        raise ValueError(
            "The implementation plan has no implementation steps."
        )

    project_root = Path(project_path).resolve()

    if not project_root.exists() or not project_root.is_dir():
        raise ValueError(
            f"Invalid project directory: {project_root}"
        )

    tracker = ChangeTracker()

    graph = build_implementation_graph(
        project_path=str(project_root),
        tracker=tracker,
        max_tool_iterations=max_tool_iterations,
    )

    initial_state = {
        "project_path": str(project_root),
        "task": task,
        "plan": plan,
        "current_step_index": 0,
        "completed_steps": [],
        "step_summaries": [],
        "messages": [],
        "changes": [],
        "tool_iterations": 0,
        "max_tool_iterations": max_tool_iterations,
        "step_review_attempts": 0,
        "max_step_retries": max_step_retries,
        "errors": [],
        "status": "running",
    }

    result = graph.invoke(
        initial_state,
        config={
            "recursion_limit": 100,
        },
    )

    return {
        "status": result.get("status", "unknown"),
        "summary": result.get("summary", ""),
        "completed_steps": result.get("completed_steps", []),
        "errors": result.get("errors", []),
        "changes": tracker.get_changes(),
        "change_summary": tracker.get_summary(),
    }
