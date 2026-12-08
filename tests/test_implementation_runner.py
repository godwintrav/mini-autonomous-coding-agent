
import pytest

from coding_agent.implementation.runner import run_implementation


VALID_PLAN = {
    "open_questions": [],
    "implementation_steps": [
        {
            "number": 1,
            "title": "Update user model",
            "description": "Add an email field.",
            "files": ["models/user.py"],
            "validation": "Inspect the updated model.",
        }
    ],
}

VALIDATION = {
    "is_valid": True,
    "ready_for_implementation": True,
}


def test_implementation_requires_approval(tmp_path):
    with pytest.raises(PermissionError):
        run_implementation(
            project_path=str(tmp_path),
            task="Add an email field",
            plan=VALID_PLAN,
            validation=VALIDATION,
            approved=False,
        )


def test_implementation_rejects_invalid_plan(tmp_path):
    validation = {
        "is_valid": False,
        "ready_for_implementation": False,
    }

    with pytest.raises(ValueError):
        run_implementation(
            project_path=str(tmp_path),
            task="Add an email field",
            plan=VALID_PLAN,
            validation=validation,
            approved=True,
        )


def test_implementation_rejects_plan_with_open_questions(tmp_path):
    plan = {
        **VALID_PLAN,
        "open_questions": [
            "Where should the email value come from?"
        ],
    }

    with pytest.raises(ValueError):
        run_implementation(
            project_path=str(tmp_path),
            task="Add an email field",
            plan=plan,
            validation=VALIDATION,
            approved=True,
        )


def test_implementation_rejects_empty_steps(tmp_path):
    plan = {
        "open_questions": [],
        "implementation_steps": [],
    }

    with pytest.raises(ValueError):
        run_implementation(
            project_path=str(tmp_path),
            task="Add an email field",
            plan=plan,
            validation=VALIDATION,
            approved=True,
        )
