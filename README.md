# Mini Autonomous Coding Agent

This project helps developers plan and execute code changes in Python projects by first researching the codebase, generating a validated implementation plan, and then optionally implementing that plan after explicit approval. It acts as an autonomous pair programmer that understands context, identifies risks, and ensures structural correctness before touching any files.

## System Architecture

The agent operates through distinct phases: exploration, planning, validation, and implementation. It uses a state-graph architecture to manage complex workflows and ensure each step is verified before proceeding.

```mermaid
flowchart LR
    User["Developer"]
    UI["Gradio UI / CLI"]
    Planner["Planning Graph"]
    Explorer["Codebase Explorer"]
    Implementer["Implementation Graph"]
    Project[("Python Project")]

    User --> UI
    UI --> Planner
    Planner --> Explorer
    Explorer --> Project
    Planner -- "Validated Plan" --> Implementer
    Implementer --> Project

    style User fill:#1e1b4b,stroke:#6366f1,stroke-width:2px,color:#fff
    style UI fill:#1e1b4b,stroke:#6366f1,stroke-width:2px,color:#fff
    style Planner fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Explorer fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Implementer fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Project fill:#0f172a,stroke:#3b82f6,stroke-width:2px,color:#fff
```

## Features

### Intelligent Codebase Exploration

The agent doesn't just guess; it actively explores your project structure. It uses AST parsing to understand imports, function definitions, and class hierarchies without executing any code. This allows it to map dependencies and identify exactly which files are relevant to a specific task.

```mermaid
sequenceDiagram
    actor Developer
    participant Agent
    participant Explorer
    participant Codebase

    Developer->>Agent: Describe task
    Agent->>Explorer: List files & Search code
    Explorer->>Codebase: Parse AST & Index symbols
    Codebase-->>Explorer: Return structure
    Explorer-->>Agent: Relevant file paths
    Agent->>Developer: Present research findings
```

### Validated Implementation Planning

Before writing any code, the agent generates a structured implementation plan. This plan includes specific steps, file modifications, and validation criteria. A dedicated validation node checks for logical errors, such as referencing non-existent files or missing test strategies, ensuring the plan is executable before any changes are made.

```mermaid
sequenceDiagram
    participant Planner
    participant Validator
    participant Developer

    Planner->>Planner: Generate draft plan
    Planner->>Validator: Submit for validation
    Validator->>Validator: Check file existence
    Validator->>Validator: Verify step logic
    alt Plan is valid
        Validator-->>Developer: Ready for approval
    else Plan has errors
        Validator-->>Planner: Request revision
        Planner->>Planner: Revise plan
    end
```

### Safe Implementation Execution

Once a plan is approved, the implementation phase begins. The agent uses a change tracker to record every modification. It executes changes step-by-step, running tests where required, and can retry failed steps if they don't meet the validation criteria. This ensures that the final output matches the approved plan exactly.

```mermaid
flowchart LR
    Start["Approved Plan"]
    Step["Execute Step"]
    Test["Run Tests"]
    Review["Review Result"]
    Track["Record Change"]
    Next["Next Step"]
    Done["Complete"]

    Start --> Step
    Step --> Test
    Test --> Review
    Review -- "Success" --> Track
    Track --> Next
    Next --> Step
    Review -- "Fail" --> Step
    Next -- "No more steps" --> Done

    style Start fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Step fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Test fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Review fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Track fill:#0f172a,stroke:#3b82f6,stroke-width:2px,color:#fff
    style Next fill:#2e1065,stroke:#8b5cf6,stroke-width:2px,color:#fff
    style Done fill:#022c22,stroke:#10b981,stroke-width:2px,color:#fff
```

### Interactive Gradio Interface

For those who prefer a visual workflow, the project includes a Gradio-based web interface. It allows you to input your project path and task, review the generated plan in a formatted markdown view, and approve implementation with a single click. You can also inspect diffs of changed files directly in the browser.

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/godwintrav/mini-autonomous-coding-agent.git
   cd mini-autonomous-coding-agent
   ```

2. Install dependencies using `uv`:
   ```bash
   uv sync
   ```

3. Configure your LLM provider. Create a `.env` file in the root directory:
   ```env
   LLM_PROVIDER=openai
   OPENAI_API_KEY=your_api_key_here
   OPENAI_MODEL=gpt-4o
   ```
   Or for local models:
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_MODEL=llama3.1
   OLLAMA_BASE_URL=http://localhost:11434
   ```

## Usage

### Command Line Interface

Use the CLI to explore a codebase or plan a task without implementing it:

```bash
uv run mini-autonomous-coding-agent --project /path/to/your/project --task "Add input validation to the user registration form"
```

If you omit the `--task` flag, the agent enters an interactive exploration mode where you can ask questions about the codebase.

### Web Interface

Launch the Gradio UI to visually review plans and manage implementation:

```bash
uv run mini-autonomous-coding-agent-ui
```

1. Enter the absolute path to your Python project on the machine running Gradio.
2. Describe the change you want to make.
3. Click **Generate plan** to see the agent's research and proposed steps.
4. If the plan is valid, click **Approve plan and implement**.
5. View the resulting file diffs in the "Changed files" section.

The project path is read by the Gradio server. When you run the UI locally,
that is your machine. When the UI is hosted remotely, the path must exist on
the host machine; a path from your browser device is not accessible to the
server.

## Technologies Used

| Technology | Purpose |
| :--- | :--- |
| [LangGraph](https://langchain-ai.github.io/langgraph/) | Stateful orchestration of agent workflows |
| [Pydantic](https://docs.pydantic.dev/) | Data validation and structured output for plans |
| [Gradio](https://www.gradio.app/) | Web-based user interface for interaction |
| [LangChain](https://www.langchain.com/) | LLM integration and tool management |
| [PyTest](https://docs.pytest.org/) | Automated testing during implementation |

## Contributing

Contributions are welcome. Please read the [Contribution Guide](./CONTRIBUTING.md) for details on how to submit pull requests, report issues, or suggest features.

## Author Info

*   **Godwin Odenigbo**
*   LinkedIn: [https://linkedin.com/in/godwin-odenigbo-251755174](https://linkedin.com/in/godwin-odenigbo-251755174)

[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Gradio](https://img.shields.io/badge/Gradio-F97316?style=for-the-badge&logo=gradio&logoColor=white)](https://www.gradio.app/)

[![Readme was generated by Dokugen](https://img.shields.io/badge/Readme%20was%20generated%20by-Dokugen-brightgreen)](https://dokugen.samueltuoyo.com)
