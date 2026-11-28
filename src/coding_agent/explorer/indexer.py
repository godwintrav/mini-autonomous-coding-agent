from pathlib import Path

from coding_agent.explorer.parser import parse_python_file


def build_codebase_index(
    project_path: str,
    files: list[str]
) -> dict:
    """Build a structural index of the Python codebase."""

    root = Path(project_path).resolve()

    index = {
        "files": {},
        "symbols": {},
        "module_dependencies": {},
    }

    for relative_path in files:

        file_path = root / relative_path

        parsed = parse_python_file(file_path)

        module_name = (
            Path(relative_path)
            .with_suffix("")
            .as_posix()
            .replace("/", ".")
        )

        index["files"][relative_path] = {
            "module": module_name,
            **parsed,
        }

        index["module_dependencies"][module_name] = []

        for function in parsed["functions"]:
            index["symbols"][function["name"]] = {
                "type": "function",
                "file": relative_path,
                "line": function["line"],
            }

        for cls in parsed["classes"]:
            index["symbols"][cls["name"]] = {
                "type": "class",
                "file": relative_path,
                "line": cls["line"],
            }

    # Resolve internal imports.
    module_names = set(index["module_dependencies"])

    for relative_path, details in index["files"].items():

        current_module = details["module"]

        for imported in details["imports"]:

            imported_module = imported["module"]

            candidates = [
                module
                for module in module_names
                if module == imported_module
                or module.endswith("." + imported_module)
            ]

            for candidate in candidates:
                if candidate not in index["module_dependencies"][current_module]:
                    index["module_dependencies"][current_module].append(
                        candidate
                    )

    return index