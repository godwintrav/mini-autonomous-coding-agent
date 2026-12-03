
from pathlib import Path

from langchain.tools import tool


def create_explorer_tools(project_path: str):
    """
    Create tools scoped to a specific project directory.
    """

    root = Path(project_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError(f"Invalid project directory: {root}")

    def resolve_project_file(file_path: str) -> Path:
        """
        Resolve a file path and ensure it stays inside the project.
        """

        target = (root / file_path).resolve()

        if not target.is_relative_to(root):
            raise ValueError("Access outside the project is not allowed")

        if not target.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        return target

    def find_python_files() -> list[str]:
        """Return project-relative Python file paths, excluding ignored folders."""

        ignored = {
            ".git",
            ".venv",
            "venv",
            "__pycache__",
            "node_modules",
            ".pytest_cache",
        }
        files = []

        for path in root.rglob("*.py"):
            if not path.is_file() or path.is_symlink():
                continue

            relative = path.relative_to(root)
            if any(
                part in ignored or part.startswith(".")
                for part in relative.parts
            ):
                continue

            files.append(relative.as_posix())

        return sorted(files)

    @tool
    def list_files() -> str:
        """List all Python files available in the project."""
        return "\n".join(find_python_files()) or "No Python files found."

    @tool
    def read_file(
        file_path: str,
        start_line: int = 1,
        end_line: int | None = None,
    ) -> str:
        """
        Read the contents of a Python file.

        Args:
            file_path: Relative path to the file.
            start_line: First line to read, starting from 1.
            end_line: Last line to read. Reads to the end if omitted.
        """

        if start_line < 1:
            return "Error: start_line must be at least 1."

        if end_line is not None and end_line < start_line:
            return "Error: end_line cannot be less than start_line."

        path = resolve_project_file(file_path)

        lines = path.read_text(encoding="utf-8").splitlines()

        selected = lines[start_line - 1:end_line]

        if not selected:
            return "No content found in the requested line range."

        return "\n".join(
            f"{line_number}: {content}"
            for line_number, content in enumerate(
                selected,
                start=start_line,
            )
        )

    @tool
    def search_code(search_term: str) -> str:
        """
        Search for a text string across Python files.

        Useful for finding function names, class names,
        variables, imports and other code references.
        """

        results = []

        for relative_path in find_python_files():
            path = resolve_project_file(relative_path)

            lines = path.read_text(
                encoding="utf-8"
            ).splitlines()

            for line_number, line in enumerate(lines, start=1):
                if search_term.lower() in line.lower():
                    results.append(
                        f"{relative_path}:{line_number}: {line.strip()}"
                    )

        return "\n".join(results) or (
            f"No matches found for '{search_term}'."
        )

    @tool
    def get_file_dependencies(file_path: str) -> str:
        """
        Return the imports and internal dependencies of a Python file.
        """

        from coding_agent.explorer.parser import parse_python_file

        path = resolve_project_file(file_path)
        parsed = parse_python_file(path)

        if parsed["error"]:
            return f"Unable to parse file: {parsed['error']}"

        imports = parsed["imports"]

        if not imports:
            return "This file does not contain any imports."

        return "\n".join(
            f"Module: {item['module']}, "
            f"Imported name: {item['name']}, "
            f"Line: {item['line']}"
            for item in imports
        )

    return [
        list_files,
        read_file,
        search_code,
        get_file_dependencies,
    ]
