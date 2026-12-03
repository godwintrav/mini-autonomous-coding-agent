
from pydantic import BaseModel, Field


class RelevantFile(BaseModel):
    path: str = Field(
        description="Relative path to an existing project file"
    )
    reason: str = Field(
        description="Why this file is relevant to the coding task"
    )
    evidence: str = Field(
        description="Code symbol, import or implementation detail supporting this choice"
    )


class ImplementationStep(BaseModel):
    number: int = Field(description="Execution order of this step")
    title: str
    description: str
    files: list[str] = Field(
        description="Existing or newly planned files involved in this step"
    )
    validation: str = Field(
        description="How to verify that this step was implemented correctly"
    )


class ImplementationPlan(BaseModel):
    task_summary: str

    relevant_files: list[RelevantFile] = Field(
        description="Existing files that need to be inspected or modified"
    )

    new_files: list[str] = Field(
        default_factory=list,
        description="New files that need to be created"
    )

    assumptions: list[str] = Field(default_factory=list)

    implementation_steps: list[ImplementationStep]

    test_strategy: list[str] = Field(
        description="Tests required to verify the implementation"
    )

    risks: list[str] = Field(default_factory=list)
