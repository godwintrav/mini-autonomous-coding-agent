
from langchain_core.messages import SystemMessage

from coding_agent.llm.provider import get_llm
from coding_agent.explorer.tools import create_explorer_tools


SYSTEM_PROMPT = """
You are an AI software engineering assistant.

Your job is to understand and explain Python codebases.

You have access to tools that allow you to explore the project.

Guidelines:

1. Explore the codebase before answering questions about its implementation.
2. Use search_code to find relevant functions, classes or variables.
3. Use read_file to inspect actual source code.
4. Use get_file_dependencies to understand imports.
5. Use list_files when you need to understand project structure.
6. Follow dependencies across files when necessary.
7. Do not assume how a function works without inspecting its implementation.
8. Base your answers on the actual source code you have inspected.
9. Include file names and line numbers when explaining implementation details.
10. If the available evidence is insufficient, say so.

You do not need to inspect every file for every question.
Only explore the parts of the codebase relevant to the user's question.

When you have enough information, provide a clear and direct answer.
"""


def create_agent_node(tools):

    llm = get_llm().bind_tools(tools)

    def agent_node(state: dict):

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            *state["messages"],
        ]

        response = llm.invoke(messages)

        return {
            "messages": [response]
        }

    return agent_node
