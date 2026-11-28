from pathlib import Path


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


def scan_project(project_path: str) -> list[str]:
    """Discover Python files in a project."""

    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(root)

    python_files = []

    for path in root.rglob("*.py"):
        if not path.is_file():
            continue

        # Ignore symlinks to avoid escaping the project.
        if path.is_symlink():
            continue

        relative_path = path.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES or part.startswith(".")
            for part in relative_path.parts
        ):
            continue

        python_files.append(str(relative_path))

    return sorted(python_files)