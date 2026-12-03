from typing import Annotated, TypedDict, Any
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages



class ExplorerState(TypedDict):
    project_path: str

    files: list[str]

    codebase_index: dict[str, Any]

    summary: str
    messages: Annotated[list[AnyMessage], add_messages]