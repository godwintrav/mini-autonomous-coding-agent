
import argparse
import json

from langchain_core.messages import HumanMessage

from coding_agent.graph.workflow import build_explorer_graph
from coding_agent.planning.workflow import build_planning_graph


def run_planner(project_path: str, task: str):

    graph = build_planning_graph(project_path)

    initial_state = {
        "project_path": project_path,
        "task": task,
        "messages": [
            HumanMessage(content=task)
        ],
        "plan": {},
        "validation": {},
    }

    result = graph.invoke(
        initial_state,
        config={
            "recursion_limit": 20,
        },
    )

    print("\n========== IMPLEMENTATION PLAN ==========\n")

    print(
        json.dumps(
            result["plan"],
            indent=2,
        )
    )

    print("\n========== VALIDATION REPORT ==========\n")

    print(
        json.dumps(
            result["validation"],
            indent=2,
        )
    )


def run_explorer(project_path: str):

    graph = build_explorer_graph(project_path)

    print("\nMini Autonomous Coding Agent")
    print("Type 'exit' to quit.\n")

    while True:

        question = input("You: ").strip()

        if question.lower() in {"exit", "quit"}:
            break

        if not question:
            continue

        initial_state = {
            "project_path": project_path,
            "messages": [
                HumanMessage(content=question)
            ],
        }

        result = graph.invoke(
            initial_state,
            config={
                "recursion_limit": 20,
            },
        )

        final_message = result["messages"][-1]

        print("\nAgent:")
        print(final_message.content)
        print()


def main():

    parser = argparse.ArgumentParser(
        description="Mini Autonomous Coding Agent"
    )

    parser.add_argument(
        "--project",
        required=True,
        help="Path to the Python project to inspect",
    )

    parser.add_argument(
        "--task",
        help="Coding task to plan",
    )

    args = parser.parse_args()

    if args.task:
        run_planner(args.project, args.task)
    else:
        run_explorer(args.project)


if __name__ == "__main__":
    main()
