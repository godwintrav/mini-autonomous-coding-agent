
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class PlanningState(TypedDict, total=False):
    project_path: str
    task: str

    messages: Annotated[list[AnyMessage], add_messages]

    research_report: str
    plan: dict
    validation: dict

    revision_count: int
    max_revisions: int

    research_iterations: int
    max_research_iterations: int