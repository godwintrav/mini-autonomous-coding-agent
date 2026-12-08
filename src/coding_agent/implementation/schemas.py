
from pydantic import BaseModel, Field


class StepExecutionReview(BaseModel):
    completed: bool = Field(
        description=(
            "Whether the implementation step was completed "
            "successfully."
        )
    )

    summary: str = Field(
        description="A concise summary of what was accomplished."
    )

    blockers: list[str] = Field(
        default_factory=list,
        description=(
            "Issues preventing successful completion of the step."
        ),
    )
