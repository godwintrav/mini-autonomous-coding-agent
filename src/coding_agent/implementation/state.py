
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class ImplementationState(TypedDict, total=False):
    project_path: str
    task: str
    plan: dict

    # Step execution
    current_step_index: int
    current_step: dict
    step_review_attempts: int
    max_step_retries: int
    completed_steps: list[int]
    step_summaries: list[str]
    step_change_start: int

    # Agent conversation
    messages: Annotated[list[AnyMessage], add_messages]

    # Change tracking
    changes: list[dict]

    # Execution limits
    tool_iterations: int
    max_tool_iterations: int

    # Step evaluation
    step_review: dict

    # Final result
    status: str
    errors: list[str]
    summary: str
