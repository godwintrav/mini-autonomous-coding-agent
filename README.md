# Mini Autonomous Coding Agent

An autonomous coding agent that researches a Python project, proposes a
validated implementation plan, and can implement it after explicit approval.

## Gradio UI

Install the project dependencies and start the web interface:

```bash
uv sync
uv run mini-autonomous-coding-agent-ui
```

Enter a project directory and a coding task, then choose **Generate plan**.
Review the plan and validation results before choosing **Approve plan and
implement**. After implementation, use the changed-files dropdown to view each
file's diff.

The existing command-line interface remains available:

```bash
uv run mini-autonomous-coding-agent --project /path/to/project --task "Describe a change"
```
