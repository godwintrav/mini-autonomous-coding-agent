"""Gradio interface for reviewing plans and running implementation."""

import gradio as gr

from coding_agent.ui.controller import (
    create_plan,
    implement_plan,
    render_file_diff,
    render_implementation,
    render_plan,
)


def generate_plan(project_path: str, task: str):
    try:
        session = create_plan(project_path, task)
    except Exception as error:
        return (
            f"Plan generation failed: {error}",
            None,
            gr.update(interactive=False),
            "",
            "",
            None,
            gr.update(choices=[], value=None, interactive=False),
            "Select a changed file to inspect its diff.",
        )

    validation = session["validation"]
    can_implement = (
        validation.get("is_valid") is True
        and validation.get("ready_for_implementation") is True
    )
    status = (
        "Plan is ready for your review. Approve it to start implementation."
        if can_implement
        else "Review the validation details. This plan cannot be implemented yet."
    )
    return (
        render_plan(session),
        session,
        gr.update(interactive=can_implement),
        status,
        "",
        None,
        gr.update(choices=[], value=None, interactive=False),
        "Select a changed file to inspect its diff.",
    )


def approve_plan(session: dict | None):
    if not session:
        return (
            "Generate a plan before approving it.",
            None,
            gr.update(choices=[], value=None, interactive=False),
            "",
        )

    try:
        result = implement_plan(session)
    except Exception as error:
        return (
            f"Implementation failed: {error}",
            None,
            gr.update(choices=[], value=None, interactive=False),
            "",
        )

    changes = result.get("change_summary", [])
    choices = [change["file_path"] for change in changes]
    selected = choices[0] if choices else None
    return (
        render_implementation(result),
        result,
        gr.update(
            choices=choices,
            value=selected,
            interactive=bool(choices),
        ),
        render_file_diff(result, selected),
    )


def show_selected_diff(result: dict | None, file_path: str | None):
    return render_file_diff(result, file_path)


def build_app() -> gr.Blocks:
    with gr.Blocks(title="Mini Autonomous Coding Agent") as app:
        gr.Markdown(
            "# Mini Autonomous Coding Agent\n"
            "Enter a project directory on the machine running this app, "
            "describe a change, review the plan, then approve implementation. "
            "The path must be absolute."
        )

        with gr.Row():
            project_path = gr.Textbox(
                label="Project path",
                placeholder="/absolute/path/on/the/Gradio/host/project",
                scale=2,
            )
            task = gr.Textbox(
                label="What should the agent do?",
                placeholder="Add validation for customer email addresses",
                lines=3,
                scale=3,
            )

        create_plan_button = gr.Button("Generate plan", variant="primary")
        status = gr.Markdown()
        plan_panel = gr.Markdown()
        plan_state = gr.State()
        approve_button = gr.Button("Approve plan and implement", interactive=False)

        gr.Markdown("## Implementation results")
        implementation_panel = gr.Markdown()
        result_state = gr.State()
        changed_file = gr.Radio(
            label="Changed files",
            choices=[],
            interactive=False,
        )
        diff_panel = gr.Markdown("Select a changed file to inspect its diff.")

        create_plan_button.click(
            generate_plan,
            inputs=[project_path, task],
            outputs=[
                plan_panel,
                plan_state,
                approve_button,
                status,
                implementation_panel,
                result_state,
                changed_file,
                diff_panel,
            ],
        )
        approve_button.click(
            approve_plan,
            inputs=[plan_state],
            outputs=[implementation_panel, result_state, changed_file, diff_panel],
        )
        changed_file.change(
            show_selected_diff,
            inputs=[result_state, changed_file],
            outputs=[diff_panel],
        )

    return app


def launch() -> None:
    build_app().launch()


if __name__ == "__main__":
    launch()
