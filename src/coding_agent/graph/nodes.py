import json

from coding_agent.explorer.scanner import scan_project
from coding_agent.explorer.indexer import build_codebase_index
from coding_agent.llm.provider import get_llm


def scan_project_node(state: dict) -> dict:
    """Discover Python files in the target project."""

    files = scan_project(state["project_path"])

    return {
        "files": files
    }


def index_codebase_node(state: dict) -> dict:
    """Parse files and build the codebase index."""

    index = build_codebase_index(
        project_path=state["project_path"],
        files=state["files"],
    )

    return {
        "codebase_index": index
    }


def summarize_codebase_node(state: dict) -> dict:
    """Use an LLM to understand and summarize the codebase."""

    llm = get_llm()

    index = state["codebase_index"]

    # Keep the initial context reasonably small.
    context = json.dumps(index, indent=2, default=str)

    if len(context) > 40000:
        context = context[:40000] + "\n[Context truncated]"

    prompt = f"""
You are an experienced Python software engineer.

Your job is to analyse the structure of an existing Python project.

Below is the structural index extracted from the project.

PROJECT FILES:
{state["files"]}

CODEBASE INDEX:
{context}

Analyse the project and produce a report containing:

1. Project Overview
   - What does the project appear to do?

2. Project Structure
   - Explain the purpose of the different files and directories.

3. Important Functions and Classes
   - Identify important functions and classes.

4. File Dependencies
   - Explain how the files depend on each other.

5. Architecture
   - Identify architectural patterns such as routes, services,
     repositories, models, and utilities where applicable.

6. Potential Areas for Further Investigation
   - Mention anything that would require reading actual source code
     before making a confident conclusion.

Only make claims supported by the supplied index.
Do not invent functionality.
"""

    response = llm.invoke(prompt)

    return {
        "summary": response.content
    }