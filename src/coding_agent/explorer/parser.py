import ast
from pathlib import Path


def parse_python_file(file_path: Path) -> dict:
    """Extract structural information from a Python file."""

    source = file_path.read_text(encoding="utf-8")

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {
            "imports": [],
            "functions": [],
            "classes": [],
            "calls": [],
            "error": str(exc),
        }

    imports = []
    functions = []
    classes = []
    calls = []

    for node in ast.walk(tree):

        # Regular imports
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append({
                    "module": alias.name,
                    "name": None,
                    "line": node.lineno,
                })

        # From imports
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""

            for alias in node.names:
                imports.append({
                    "module": module,
                    "name": alias.name,
                    "line": node.lineno,
                })

        # Function definitions
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({
                "name": node.name,
                "line": node.lineno,
                "async": isinstance(node, ast.AsyncFunctionDef),
                "parameters": [
                    arg.arg for arg in node.args.args
                ],
            })

        # Class definitions
        elif isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "line": node.lineno,
                "bases": [
                    ast.unparse(base)
                    for base in node.bases
                ],
            })

        # Function and method calls
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                call_name = node.func.id

            elif isinstance(node.func, ast.Attribute):
                call_name = ast.unparse(node.func)

            else:
                continue

            calls.append({
                "name": call_name,
                "line": node.lineno,
            })

    return {
        "imports": imports,
        "functions": functions,
        "classes": classes,
        "calls": calls,
        "error": None,
    }