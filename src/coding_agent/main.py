
import argparse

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
        "revision_count": 0,
        "max_revisions": 2,
        "max_research_iterations": 10
    }

    result = graph.invoke(
        initial_state,
        config={
            "recursion_limit": 30,
        },
    )

    plan = result["plan"]
    validation = result["validation"]

    print("\nIMPLEMENTATION PLAN")
    print("=" * 50)

    print(plan["task_summary"])

    print("\nIMPLEMENTATION STEPS")

    for step in plan["implementation_steps"]:
        print(f"\n{step['number']}. {step['title']}")
        print(step["description"])
        print(f"Files: {step['files']}")
        print(f"Validation: {step['validation']}")

    print("\nVALIDATION")
    print("=" * 50)

    print(f"Valid: {validation['is_valid']}")
    print(f"Ready: {validation['ready_for_implementation']}")
    print(f"Revisions: {result.get('revision_count', 0)}")

    if validation["errors"]:
        print("\nErrors:")
        for error in validation["errors"]:
            print(f"- {error}")

    if validation["warnings"]:
        print("\nWarnings:")
        for warning in validation["warnings"]:
            print(f"- {warning}")

    if plan["open_questions"]:
        print("\nOPEN QUESTIONS")
        for question in plan["open_questions"]:
            print(f"- {question}")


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
                "recursion_limit": 30,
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
