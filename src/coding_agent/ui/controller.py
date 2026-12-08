"""UI-facing orchestration for the planning and implementation workflows."""

from pathlib import Path

from langchain_core.messages import HumanMessage

from coding_agent.implementation.runner import run_implementation
from coding_agent.planning.workflow import build_planning_graph


def create_plan(project_path: str, task: str) -> dict:
    """Run the planning workflow and return its plan and validation."""

    if not project_path or not project_path.strip():
        raise ValueError("Enter the absolute path to a project directory.")

    root = Path(project_path.strip()).expanduser()
    if not root.is_absolute():
        raise ValueError(
            "Project path must be absolute on the machine running Gradio."
        )

    root = root.resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(
            f"Project directory does not exist on the Gradio host: {root}"
        )
    if not task.strip():
        raise ValueError("Describe the change you want the agent to make.")

    graph = build_planning_graph(str(root))
    result = graph.invoke(
        {
            "project_path": str(root),
            "task": task.strip(),
            "messages": [HumanMessage(content=task.strip())],
            "revision_count": 0,
            "max_revisions": 2,
            "max_research_iterations": 10,
        },
        config={"recursion_limit": 30},
    )

    return {
        "project_path": str(root),
        "task": task.strip(),
        "plan": result["plan"],
        "validation": result["validation"],
        "revision_count": result.get("revision_count", 0),
    }


def implement_plan(session: dict) -> dict:
    """Run implementation for a plan explicitly approved in the UI."""

    if not session:
        raise ValueError("Generate a plan before approving implementation.")

    return run_implementation(
        project_path=session["project_path"],
        task=session["task"],
        plan=session["plan"],
        validation=session["validation"],
        approved=True,
    )


def render_plan(session: dict) -> str:
    """Format a plan for the review panel."""

    plan = session["plan"]
    validation = session["validation"]
    lines = [f"## {plan['task_summary']}", "", "### Implementation steps"]

    for step in plan["implementation_steps"]:
        lines.extend(
            [
                "",
                f"**{step['number']}. {step['title']}**",
                step["description"],
                f"- Files: {', '.join(f'`{path}`' for path in step['files']) or 'None listed'}",
                f"- Validation: {step['validation']}",
            ]
        )

    for heading, key in (
        ("Relevant files", "relevant_files"),
        ("Test strategy", "test_strategy"),
        ("Assumptions", "assumptions"),
        ("Risks", "risks"),
        ("Open questions", "open_questions"),
    ):
        items = plan.get(key, [])
        if items:
            lines.extend(["", f"### {heading}"])
            for item in items:
                if isinstance(item, dict):
                    lines.append(
                        f"- `{item['path']}` — {item.get('reason', '')} "
                        f"{item.get('evidence', '')}"
                    )
                else:
                    lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "### Validation",
            f"- Valid: **{validation.get('is_valid', False)}**",
            f"- Ready for implementation: **{validation.get('ready_for_implementation', False)}**",
            f"- Plan revisions: **{session.get('revision_count', 0)}**",
        ]
    )

    for error in validation.get("errors", []):
        lines.append(f"- Error: {error}")
    for warning in validation.get("warnings", []):
        lines.append(f"- Warning: {warning}")

    return "\n".join(lines)


def render_implementation(result: dict) -> str:
    """Format the implementation outcome and available changed files."""

    lines = [
        f"**Status:** {result['status']}",
        "",
        result.get("summary", ""),
    ]
    if result.get("errors"):
        lines.extend(["", "### Issues"])
        lines.extend(f"- {error}" for error in result["errors"])
    return "\n".join(lines)


def render_file_diff(result: dict | None, file_path: str | None) -> str:
    """Return a selected file's unified diff as readable Markdown."""

    if not result or not file_path:
        return "Select a changed file to inspect its diff."

    for change in result.get("change_summary", []):
        if change["file_path"] == file_path:
            diff = change.get("diff") or "No textual diff was recorded."
            return f"### `{file_path}`\n\n```diff\n{diff}\n```"

    return f"No change details were found for `{file_path}`."
