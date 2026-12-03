
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class PlanningState(TypedDict):
    project_path: str
    task: str

    messages: Annotated[list[AnyMessage], add_messages]

    plan: dict[str, Any]
    validation: dict[str, Any]
    research_report: str