
from langchain_core.messages import SystemMessage, HumanMessage

from coding_agent.explorer.scanner import scan_project
from coding_agent.llm.provider import get_llm
from coding_agent.explorer.tools import create_explorer_tools
from coding_agent.planning.schemas import ImplementationPlan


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
            "messages": [response]
        }

    return planning_agent_node


def generate_plan_node(state: dict):

    llm = get_llm().with_structured_output(
        ImplementationPlan
    )

    research_report = state["messages"][-1].content

    prompt = f"""
Create a structured implementation plan.

CODING TASK:
{state["task"]}

CODEBASE RESEARCH:
{research_report}

Requirements:

- Only reference existing files supported by the research.
- Separate existing files from proposed new files.
- Generate ordered implementation steps.
- Include validation criteria.
- Include a test strategy.
- Identify assumptions and risks.
- Do not generate implementation code.

Return the implementation plan.
"""

    plan = llm.invoke(prompt)

    return {
        "plan": plan.model_dump()
    }

def validate_plan_node(state: dict):

    plan = state["plan"]

    existing_files = set(
        scan_project(state["project_path"])
    )

    errors = []
    warnings = []

    relevant_files = plan["relevant_files"]
    new_files = plan["new_files"]
    steps = plan["implementation_steps"]

    if not relevant_files:
        errors.append(
            "The plan does not identify any relevant existing files."
        )

    if not steps:
        errors.append(
            "The plan does not contain implementation steps."
        )

    if not plan["test_strategy"]:
        errors.append(
            "The plan does not contain a test strategy."
        )

    # Check that relevant files actually exist.
    for file in relevant_files:

        path = file["path"]

        if path not in existing_files:
            errors.append(
                f"Relevant file does not exist: {path}"
            )

    # Check that proposed new files are genuinely new.
    for file_path in new_files:

        if file_path in existing_files:
            errors.append(
                f"Proposed new file already exists: {file_path}"
            )

    # Check that implementation steps reference valid files.
    allowed_files = existing_files | set(new_files)

    for step in steps:

        if not step["title"].strip():
            errors.append(
                f"Step {step['number']} has no title."
            )

        if not step["validation"].strip():
            errors.append(
                f"Step {step['number']} has no validation criteria."
            )

        for file_path in step["files"]:

            if file_path not in allowed_files:
                errors.append(
                    f"Step {step['number']} references an "
                    f"unknown file: {file_path}"
                )

    # Check for duplicate or unordered step numbers.
    step_numbers = [
        step["number"] for step in steps
    ]

    expected_numbers = list(range(1, len(steps) + 1))

    if sorted(step_numbers) != expected_numbers:
        errors.append(
            "Implementation step numbers must be unique "
            "and sequential, starting from 1."
        )

    if not plan["risks"]:
        warnings.append(
            "No implementation risks were identified. "
            "Confirm that the task has no relevant edge cases."
        )

    return {
        "validation": {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "existing_file_count": len(existing_files),
            "checked_relevant_files": len(relevant_files),
            "checked_steps": len(steps),
        }
    }