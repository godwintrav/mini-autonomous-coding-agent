
import json

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    RemoveMessage,
)
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from coding_agent.llm.provider import get_llm
from coding_agent.implementation.schemas import StepExecutionReview


IMPLEMENTATION_PROMPT = """
You are an autonomous software implementation agent.

Your responsibility is to implement ONE step from an approved
implementation plan.

You have access to tools for:
- Listing project files.
- Reading existing files.
- Searching project code.
- Getting file dependencies.
- Creating new files.
- Modifying existing files.
- Running named Python test files with the project test runner.

IMPORTANT RULES:

1. Work only on the current implementation step.
2. Follow the approved plan and preserve its intended behaviour.
3. Inspect relevant source files before modifying them.
4. Use edit_file for existing files.
5. Use write_file for new files.
6. Never overwrite existing files.
7. Never invent existing functions, classes, APIs or dependencies.
8. Preserve backward compatibility unless the plan explicitly
   requires a breaking change.
9. Do not make unrelated modifications.
10. If a tool fails, investigate the error before trying again.
11. Do not claim a modification succeeded unless the tool confirms it.
12. Do not run shell commands. When a step's validation requires tests,
    use run_tests with the named test files and report its actual output.
13. Do not modify files outside the approved project.
14. Do not start implementing future steps.
15. If the current step cannot be completed safely, explain why.
16. Complete every file and acceptance criterion listed in the current
    step before summarizing it. If tests are listed, add or update those
    tests as part of the step.
17. If review feedback is provided, address each blocker before finishing.

When the current step is complete, provide a concise summary
of what you implemented.

If you cannot complete it, explain the blocker clearly.
"""


STEP_REVIEW_PROMPT = """
You are reviewing the execution of a software implementation step.

Determine whether the current step was successfully completed.

Consider:
- The implementation step's description.
- The files involved.
- The agent's conversation and tool results.
- The actual file changes and diffs.
- Any errors or failed tool calls.

Rules:
1. Do not mark a step complete simply because the agent says it is.
2. Look for evidence that the requested work was actually performed.
3. If a required modification failed, the step is not complete.
4. If the step is an inspection or planning-only step, it may be
   completed without file modifications when the evidence supports it.
5. Do not invent successful changes.
6. If uncertain, mark the step incomplete and explain the blocker.
7. Check every file and validation requirement explicitly listed in the
   current step. A code change without its requested tests is incomplete.
8. For requested tests, inspect the test file and changed tests in the
   recorded diffs; do not assume tests exist just because the agent says so.

Return a structured review.
"""


def prepare_step_node(state: dict) -> dict:
    """
    Prepare the next implementation step and reset the
    agent conversation and tool iteration counter.
    """

    steps = state["plan"]["implementation_steps"]
    step_index = state["current_step_index"]

    if step_index >= len(steps):
        raise ValueError("No implementation step remains")

    current_step = steps[step_index]

    return {
        "current_step": current_step,
        "tool_iterations": 0,
        "step_review_attempts": 0,
        "step_change_start": len(state.get("changes", [])),
        "step_review": {},
        "messages": [
            RemoveMessage(id=REMOVE_ALL_MESSAGES)
        ],
    }


def prepare_step_retry_node(state: dict) -> dict:
    """Send review feedback back to the agent for a bounded repair attempt."""

    review = state.get("step_review", {})
    blockers = review.get("blockers", [])
    feedback = [
        "The step review found that this step is incomplete.",
        f"Review summary: {review.get('summary', 'No summary provided.')}",
        "Address each blocker below, using the project tools as needed, "
        "then finish the current step:",
    ]
    feedback.extend(f"- {blocker}" for blocker in blockers)

    return {
        "step_review_attempts": state.get("step_review_attempts", 0) + 1,
        "tool_iterations": 0,
        "messages": [HumanMessage(content="\n".join(feedback))],
    }


def create_implementation_agent_node(tools):
    llm = get_llm().bind_tools(tools)

    def implementation_agent_node(state: dict) -> dict:
        plan = state["plan"]
        current_step = state["current_step"]

        system_prompt = (
            IMPLEMENTATION_PROMPT
            + "\n\nORIGINAL TASK:\n"
            + state["task"]
            + "\n\nAPPROVED IMPLEMENTATION PLAN:\n"
            + json.dumps(plan, indent=2)
            + "\n\nCURRENT IMPLEMENTATION STEP:\n"
            + json.dumps(current_step, indent=2)
            + "\n\nCOMPLETED STEPS:\n"
            + str(state.get("completed_steps", []))
        )

        messages = [
            SystemMessage(content=system_prompt),
            *state.get("messages", []),
        ]

        response = llm.invoke(messages)

        return {
            "messages": [response],
        }

    return implementation_agent_node


def route_after_agent(state: dict) -> str:
    """
    Decide whether the agent should execute tools,
    finish the current step, or stop because of the limit.
    """

    messages = state.get("messages", [])

    if not messages:
        return "fail"

    last_message = messages[-1]

    if getattr(last_message, "tool_calls", None):
        if (
            state["tool_iterations"]
            >= state["max_tool_iterations"]
        ):
            return "limit_reached"

        return "tools"

    return "evaluate"


def record_tool_iteration_node(state: dict) -> dict:
    return {
        "tool_iterations": state["tool_iterations"] + 1
    }


def capture_changes_node(state: dict, tracker) -> dict:
    """
    Synchronise the external change tracker with graph state.
    """

    return {
        "changes": tracker.get_changes()
    }


def evaluate_step_node(state: dict) -> dict:
    """
    Use structured output to evaluate the current step.
    """

    llm = get_llm().with_structured_output(
        StepExecutionReview
    )

    messages = []

    for message in state.get("messages", []):
        messages.append({
            "role": getattr(message, "type", "unknown"),
            "content": str(message.content),
            "tool_calls": getattr(message, "tool_calls", []),
        })

    changes = state.get("changes", [])
    step_change_start = state.get("step_change_start", 0)

    step_changes = changes[step_change_start:]

    review_input = {
        "task": state["task"],
        "current_step": state["current_step"],
        "conversation": messages,
        "file_changes": step_changes,
    }

    review = llm.invoke([
        SystemMessage(content=STEP_REVIEW_PROMPT),
        SystemMessage(
            content=json.dumps(review_input, indent=2)
        ),
    ])

    return {
        "step_review": review.model_dump()
    }


def route_after_evaluation(state: dict) -> str:
    review = state.get("step_review", {})

    if review.get("completed") is True:
        return "advance"

    if (
        state.get("step_review_attempts", 0)
        < state.get("max_step_retries", 2)
    ):
        return "retry"

    return "fail"


def advance_step_node(state: dict) -> dict:
    current_step = state["current_step"]

    completed_steps = list(
        state.get("completed_steps", [])
    )

    completed_steps.append(current_step["number"])

    summaries = list(
        state.get("step_summaries", [])
    )

    summaries.append(
        review_summary(state.get("step_review", {}))
    )

    return {
        "current_step_index": (
            state["current_step_index"] + 1
        ),
        "completed_steps": completed_steps,
        "step_summaries": summaries,
    }


def review_summary(review: dict) -> str:
    return review.get("summary", "Step completed.")


def route_after_advance(state: dict) -> str:
    steps = state["plan"]["implementation_steps"]

    if state["current_step_index"] < len(steps):
        return "next_step"

    return "finish"


def fail_step_node(state: dict) -> dict:
    review = state.get("step_review", {})

    blockers = review.get("blockers", [])

    current_step = state.get("current_step", {})

    error = (
        f"Step {current_step.get('number', '?')} "
        f"could not be completed."
    )

    errors = list(state.get("errors", []))
    errors.append(error)
    errors.extend(blockers)

    return {
        "status": "failed",
        "errors": errors,
        "summary": (
            review.get("summary")
            or "Implementation stopped before completion."
        ),
    }


def iteration_limit_node(state: dict) -> dict:
    current_step = state.get("current_step", {})

    error = (
        f"Maximum tool iterations reached for step "
        f"{current_step.get('number', '?')}."
    )

    return {
        "status": "failed",
        "errors": [error],
        "summary": (
            "Implementation stopped because the agent "
            "reached its tool iteration limit."
        ),
    }


def finish_implementation_node(state: dict) -> dict:
    summaries = state.get("step_summaries", [])

    return {
        "status": "completed",
        "summary": "\n".join(
            f"- {summary}" for summary in summaries
        ),
        "errors": [],
    }
