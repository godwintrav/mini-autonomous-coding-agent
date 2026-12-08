
from pathlib import Path
import json

from langchain_core.messages import SystemMessage, HumanMessage

from coding_agent.explorer.scanner import scan_project
from coding_agent.llm.provider import get_llm
from coding_agent.explorer.tools import create_explorer_tools
from coding_agent.planning.schemas import ImplementationPlan

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
}


PLANNING_PROMPT = """
You are a senior software engineer responsible for planning
changes to an existing codebase.

Your task is to investigate the codebase and create a
practical implementation plan.

You have tools to inspect the project.

RESEARCH GUIDELINES:

1. Find the files relevant to the coding task.
2. Read their actual source code.
3. Follow imports and function calls where necessary.
4. Look for existing patterns and reusable utilities.
5. Inspect tests related to the affected functionality.
6. Identify dependencies and potential side effects.



PLANNING GUIDELINES:

1. Identify existing files that need modification.
2. Identify any new files that need to be created.
3. Generate ordered, actionable implementation steps.
4. Include validation criteria for each step.
5. Include an appropriate test strategy.
6. Identify risks and assumptions.
7. Do not invent files or functionality.
8. Do not modify any files.

Continue investigating until you have enough information
to create a reliable implementation plan.

When you have finished investigating, respond with a
concise research summary. Do not generate the final
implementation plan yet.
"""


def create_planning_agent_node(tools):

    llm = get_llm().bind_tools(tools)

    def planning_agent_node(state: dict):

        messages = [
            SystemMessage(content=PLANNING_PROMPT),
            *state["messages"],
        ]

        response = llm.invoke(messages)

        return {
            "messages": [response],
            "research_iterations": (
                state.get("research_iterations", 0) + 1
            ),
        }

    return planning_agent_node


def generate_plan_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(ImplementationPlan)

    prompt = f"""
You are a senior software engineer creating an implementation plan.

Task:
{state["task"]}

Codebase research:
{state["research_report"]}

Create a practical implementation plan.

Requirements:
1. Only reference files and code details supported by the research.
2. Identify relevant existing files and provide evidence for each.
3. Declare every file that needs to be created in new_files.
4. Identify concrete test files in test_files.
5. Every new file must be included in an implementation step.
6. Every test file must be included in an implementation step.
7. Keep implementation and its directly related tests in the same step
   whenever practical, so each step can be reviewed as a complete change.
8. Include a test strategy.
9. Identify assumptions and unresolved questions.
10. Do not silently invent missing requirements or data sources.
11. Preserve existing APIs and behavior unless the task explicitly requires changing them.

API compatibility:

1. Preserve existing function return types unless the task
   explicitly requires changing them.
2. Preserve existing constructor usage where possible.
3. Do not invent constructor arguments or default values.
4. Do not invent user data, database records or email addresses.
5. Investigate all existing callers before recommending
   changes to a function or class.
6. Clearly distinguish observed codebase behaviour from
   assumptions and proposed changes.

If the task is ambiguous, use open_questions to identify what needs clarification.


Return a complete implementation plan.
"""

    plan = llm.invoke(prompt)

    return {"plan": plan.model_dump()}

def get_project_files(project_path: str) -> set[str]:
    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(root)

    files = set()

    for path in root.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue

        relative_path = path.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES or part.startswith(".")
            for part in relative_path.parts[:-1]
        ):
            continue

        files.add(relative_path.as_posix())

    return files


def is_safe_relative_path(
    project_path: str,
    file_path: str
) -> bool:
    root = Path(project_path).resolve()

    if not file_path or "\\" in file_path:
        return False

    relative_path = Path(file_path)

    if relative_path.is_absolute() or ".." in relative_path.parts:
        return False

    target = (root / relative_path).resolve()

    return target.is_relative_to(root)


def validate_plan_node(state: dict) -> dict:
    plan = state["plan"]
    project_path = state["project_path"]

    existing_files = get_project_files(project_path)

    errors = []
    warnings = []

    relevant_files = plan.get("relevant_files", [])
    new_files = plan.get("new_files", [])
    test_files = plan.get("test_files", [])
    steps = plan.get("implementation_steps", [])

    # Basic plan completeness

    if not relevant_files:
        errors.append(
            "The plan does not identify any relevant existing files."
        )

    if not steps:
        errors.append(
            "The plan does not contain implementation steps."
        )

    if not plan.get("test_strategy"):
        errors.append(
            "The plan does not contain a test strategy."
        )

    if not test_files:
        errors.append(
            "The plan does not identify any concrete test files."
        )

    # Validate relevant existing files

    for file in relevant_files:
        path = file["path"]

        if not is_safe_relative_path(project_path, path):
            errors.append(
                f"Relevant file contains an unsafe path: {path}"
            )
            continue

        if path not in existing_files:
            errors.append(
                f"Relevant file does not exist: {path}"
            )

        if not file.get("evidence", "").strip():
            errors.append(
                f"Relevant file has no supporting evidence: {path}"
            )

    # Validate proposed new files

    for file_path in new_files:
        if not is_safe_relative_path(project_path, file_path):
            errors.append(
                f"New file contains an unsafe path: {file_path}"
            )
            continue

        if file_path in existing_files:
            errors.append(
                f"Proposed new file already exists: {file_path}"
            )

    allowed_files = existing_files | set(new_files)

    # Validate files referenced by implementation steps

    step_numbers = []

    for step in steps:
        number = step["number"]
        step_numbers.append(number)

        if not step["title"].strip():
            errors.append(
                f"Step {number} has no title."
            )

        if not step["validation"].strip():
            errors.append(
                f"Step {number} has no validation criteria."
            )

        for file_path in step["files"]:
            if not is_safe_relative_path(project_path, file_path):
                errors.append(
                    f"Step {number} contains an unsafe file path: {file_path}"
                )
                continue

            if file_path not in allowed_files:
                errors.append(
                    f"Step {number} references an unknown file: {file_path}"
                )

    expected_numbers = list(range(1, len(steps) + 1))

    if sorted(step_numbers) != expected_numbers:
        errors.append(
            "Implementation step numbers must be unique and sequential, starting from 1."
        )

    # Every proposed new file should be included in an implementation step

    referenced_files = {
        file_path
        for step in steps
        for file_path in step["files"]
    }

    for file_path in new_files:
        if file_path not in referenced_files:
            errors.append(
                f"New file is not referenced by any implementation step: {file_path}"
            )

    # Validate test files

    for test_file in test_files:
        if not is_safe_relative_path(project_path, test_file):
            errors.append(
                f"Test file contains an unsafe path: {test_file}"
            )
            continue

        if not test_file.endswith(".py"):
            errors.append(
                f"Test file must be a Python file: {test_file}"
            )
            continue

        if test_file not in existing_files and test_file not in new_files:
            errors.append(
                f"Test file does not exist and is not declared in new_files: {test_file}"
            )

        if test_file not in referenced_files:
            errors.append(
                f"Test file is not referenced by any implementation step: {test_file}"
            )

    # Risks are not mandatory, but their absence deserves attention

    if not plan.get("risks"):
        warnings.append(
            "No implementation risks were identified. Confirm that the task has no relevant edge cases."
        )

    open_questions = plan.get("open_questions", [])

    is_valid = len(errors) == 0
    needs_clarification = len(open_questions) > 0

    return {
        "validation": {
            "is_valid": is_valid,
            "needs_clarification": needs_clarification,
            "ready_for_implementation": (
                is_valid
            ),
            "errors": errors,
            "warnings": warnings,
            "existing_file_count": len(existing_files),
            "checked_relevant_files": len(relevant_files),
            "checked_test_files": len(test_files),
            "checked_steps": len(steps),
        }
    }

def capture_research_report_node(state: dict) -> dict:
    messages = state["messages"]

    if not messages:
        raise ValueError("No research report was produced.")

    research_report = messages[-1].content

    if not isinstance(research_report, str):
        research_report = str(research_report)

    if not research_report.strip():
        raise ValueError("The research report is empty.")

    return {"research_report": research_report}

def revise_plan_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(ImplementationPlan)

    previous_plan = state["plan"]
    validation = state["validation"]

    prompt = f"""
You are revising an implementation plan for a software engineering task.

Original task:
{state["task"]}

Codebase research:
{state["research_report"]}

Previous implementation plan:
{json.dumps(previous_plan, indent=2)}

Validation errors:
{json.dumps(validation["errors"], indent=2)}

Your job is to produce a corrected implementation plan.

Rules:
1. Fix every validation error.
2. Do not invent files, functions, classes, imports, or APIs.
3. Only reference existing files or files declared in new_files.
4. Every new file must appear in at least one implementation step.
5. Every test file must either already exist or be declared in new_files.
6. Every test file must appear in at least one implementation step.
7. Keep the original task requirements intact.
8. Preserve valid parts of the previous plan where possible.
9. Do not remove a legitimate open question just to make the plan appear complete.
10. If information is genuinely missing, add it to open_questions.
11. Keep implementation steps in a logical execution order.
12. Keep implementation and its directly related tests in the same step
    whenever practical, so each step can be reviewed as a complete change.

Do not make a plan pass validation by removing required
implementation steps, test files or relevant files.

Correct the underlying issue instead.

Preserve the task requirements and existing API behaviour.

Return the complete corrected plan using the required structured output.
"""

    revised_plan = llm.invoke(prompt)

    return {
        "plan": revised_plan.model_dump(),
        "revision_count": state.get("revision_count", 0) + 1,
    }
