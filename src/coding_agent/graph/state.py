from typing import TypedDict, Any


class ExplorerState(TypedDict):
    project_path: str

    files: list[str]

    codebase_index: dict[str, Any]

    summary: str