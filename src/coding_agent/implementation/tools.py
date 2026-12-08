
from pathlib import Path

from langchain_core.tools import tool

from coding_agent.implementation.change_tracker import ChangeTracker


def resolve_project_file(
    project_path: str,
    file_path: str,
) -> Path:
    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Invalid project directory: {root}")

    relative_path = Path(file_path)

    if (
        not file_path
        or relative_path.is_absolute()
        or ".." in relative_path.parts
    ):
        raise ValueError("Invalid project file path")

    target = (root / relative_path).resolve()

    if not target.is_relative_to(root):
        raise ValueError("Access outside the project is not allowed")

    return target


def create_implementation_tools(
    project_path: str,
    tracker: ChangeTracker,
):
    @tool
    def write_file(file_path: str, content: str) -> str:
        """Create a new text file inside the project.

        Use this tool only when the file does not already exist.
        Existing files must be modified using edit_file.
        """

        target = resolve_project_file(project_path, file_path)

        if target.exists():
            raise FileExistsError(
                f"File already exists: {file_path}. "
                "Use edit_file to modify it."
            )

        target.parent.mkdir(parents=True, exist_ok=True)

        target.write_text(content, encoding="utf-8")

        tracker.record(
            action="created",
            file_path=file_path,
            before_content=None,
            after_content=content,
        )

        return f"Successfully created {file_path}"

    @tool
    def edit_file(
        file_path: str,
        old_text: str,
        new_text: str,
    ) -> str:
        """Replace an exact section of an existing text file.

        The old_text must match exactly once.
        If it does not match or matches multiple times,
        the file will not be modified.
        """

        target = resolve_project_file(project_path, file_path)

        if not target.exists() or not target.is_file():
            raise FileNotFoundError(
                f"File does not exist: {file_path}"
            )

        original_content = target.read_text(encoding="utf-8")

        if not old_text:
            raise ValueError("old_text cannot be empty")

        match_count = original_content.count(old_text)

        if match_count == 0:
            raise ValueError(
                f"The supplied old_text was not found in {file_path}"
            )

        if match_count > 1:
            raise ValueError(
                f"The supplied old_text appears {match_count} times "
                f"in {file_path}. Provide a more specific section."
            )

        updated_content = original_content.replace(
            old_text,
            new_text,
            1,
        )

        target.write_text(updated_content, encoding="utf-8")

        tracker.record(
            action="modified",
            file_path=file_path,
            before_content=original_content,
            after_content=updated_content,
        )

        return f"Successfully modified {file_path}"

    return [write_file, edit_file]
