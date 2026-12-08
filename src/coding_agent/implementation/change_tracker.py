
from dataclasses import dataclass, asdict
from difflib import unified_diff


@dataclass
class FileChange:
    action: str
    file_path: str
    before_content: str | None
    after_content: str
    diff: str


class ChangeTracker:
    def __init__(self):
        self._changes: list[FileChange] = []

    def record(
        self,
        action: str,
        file_path: str,
        before_content: str | None,
        after_content: str,
    ) -> None:
        before_lines = (
            before_content.splitlines(keepends=True)
            if before_content is not None
            else []
        )

        after_lines = after_content.splitlines(keepends=True)

        diff = "".join(
            unified_diff(
                before_lines,
                after_lines,
                fromfile=f"a/{file_path}",
                tofile=f"b/{file_path}",
            )
        )

        self._changes.append(
            FileChange(
                action=action,
                file_path=file_path,
                before_content=before_content,
                after_content=after_content,
                diff=diff,
            )
        )

    def get_changes(self) -> list[dict]:
        return [
            asdict(change)
            for change in self._changes
        ]

    def get_summary(self) -> list[dict]:
        return [
            {
                "action": change.action,
                "file_path": change.file_path,
                "diff": change.diff,
            }
            for change in self._changes
        ]

    def has_changes(self) -> bool:
        return bool(self._changes)

    def clear(self) -> None:
        self._changes.clear()
