
import pytest

from coding_agent.implementation.tools import (
    create_implementation_tools,
)
from coding_agent.implementation.change_tracker import ChangeTracker


@pytest.fixture
def project(tmp_path):
    return str(tmp_path)


@pytest.fixture
def tracker():
    return ChangeTracker()


def get_tools(project, tracker):
    tools = create_implementation_tools(project, tracker)

    return {
        tool.name: tool
        for tool in tools
    }


def test_write_file_creates_new_file(project, tracker):
    tools = get_tools(project, tracker)

    result = tools["write_file"].invoke({
        "file_path": "models/user.py",
        "content": "class User:\n    pass\n",
    })

    created_file = project + "/models/user.py"

    with open(created_file, encoding="utf-8") as file:
        assert file.read() == "class User:\n    pass\n"

    assert "Successfully created" in result
    assert len(tracker.get_changes()) == 1


def test_write_file_does_not_overwrite_existing_file(
    project,
    tracker,
):
    tools = get_tools(project, tracker)

    tools["write_file"].invoke({
        "file_path": "user.py",
        "content": "original",
    })

    with pytest.raises(Exception):
        tools["write_file"].invoke({
            "file_path": "user.py",
            "content": "replacement",
        })

    assert len(tracker.get_changes()) == 1


def test_edit_file_replaces_exact_text(project, tracker):
    tools = get_tools(project, tracker)

    tools["write_file"].invoke({
        "file_path": "user.py",
        "content": "name = 'Alice'\n",
    })

    result = tools["edit_file"].invoke({
        "file_path": "user.py",
        "old_text": "name = 'Alice'",
        "new_text": "name = 'Bob'",
    })

    with open(f"{project}/user.py", encoding="utf-8") as file:
        assert file.read() == "name = 'Bob'\n"

    assert "Successfully modified" in result
    assert len(tracker.get_changes()) == 2


def test_edit_file_fails_when_text_not_found(project, tracker):
    tools = get_tools(project, tracker)

    tools["write_file"].invoke({
        "file_path": "user.py",
        "content": "name = 'Alice'",
    })

    with pytest.raises(Exception):
        tools["edit_file"].invoke({
            "file_path": "user.py",
            "old_text": "name = 'Bob'",
            "new_text": "name = 'Charlie'",
        })

    assert len(tracker.get_changes()) == 1


def test_edit_file_fails_when_text_is_ambiguous(project, tracker):
    tools = get_tools(project, tracker)

    tools["write_file"].invoke({
        "file_path": "user.py",
        "content": "name = 'Alice'\nname = 'Alice'",
    })

    with pytest.raises(Exception):
        tools["edit_file"].invoke({
            "file_path": "user.py",
            "old_text": "name = 'Alice'",
            "new_text": "name = 'Bob'",
        })

    assert len(tracker.get_changes()) == 1


def test_tools_reject_paths_outside_project(project, tracker):
    tools = get_tools(project, tracker)

    with pytest.raises(Exception):
        tools["write_file"].invoke({
            "file_path": "../outside.py",
            "content": "malicious content",
        })

    assert not tracker.has_changes()


def test_change_tracker_records_diff(project, tracker):
    tools = get_tools(project, tracker)

    tools["write_file"].invoke({
        "file_path": "user.py",
        "content": "name = 'Alice'\n",
    })

    tools["edit_file"].invoke({
        "file_path": "user.py",
        "old_text": "Alice",
        "new_text": "Bob",
    })

    changes = tracker.get_summary()

    assert len(changes) == 2
    assert changes[0]["action"] == "created"
    assert changes[1]["action"] == "modified"
    assert "-name = 'Alice'" in changes[1]["diff"]
    assert "+name = 'Bob'" in changes[1]["diff"]
