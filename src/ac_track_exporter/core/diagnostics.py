"""Structured diagnostics shared by validator, exporter and CLI.

Three severities, as required by docs/validation-rules.md:

* ``ERROR``   - export must stop; the result would not load or would be wrong.
* ``WARNING`` - export continues; the result probably works but needs review.
* ``HINT``    - suggestion, never blocks anything.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    HINT = "hint"


@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str
    message: str
    subject: str = ""

    def format(self) -> str:
        where = f" [{self.subject}]" if self.subject else ""
        return f"{self.severity.value.upper():7} {self.code}{where}: {self.message}"


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)

    def add(self, severity: Severity, code: str, message: str, subject: str = "") -> None:
        self.issues.append(Issue(severity, code, message, subject))

    def error(self, code: str, message: str, subject: str = "") -> None:
        self.add(Severity.ERROR, code, message, subject)

    def warning(self, code: str, message: str, subject: str = "") -> None:
        self.add(Severity.WARNING, code, message, subject)

    def hint(self, code: str, message: str, subject: str = "") -> None:
        self.add(Severity.HINT, code, message, subject)

    def extend(self, other: Report) -> None:
        self.issues.extend(other.issues)

    def by_severity(self, severity: Severity) -> list[Issue]:
        return [i for i in self.issues if i.severity is severity]

    @property
    def has_errors(self) -> bool:
        return any(i.severity is Severity.ERROR for i in self.issues)

    def codes(self) -> set[str]:
        return {i.code for i in self.issues}

    def format(self) -> str:
        order = {Severity.ERROR: 0, Severity.WARNING: 1, Severity.HINT: 2}
        lines = [i.format() for i in sorted(self.issues, key=lambda i: order[i.severity])]
        counts = (
            f"{len(self.by_severity(Severity.ERROR))} error(s), "
            f"{len(self.by_severity(Severity.WARNING))} warning(s), "
            f"{len(self.by_severity(Severity.HINT))} hint(s)"
        )
        return "\n".join([*lines, counts])


class ExportAborted(RuntimeError):
    """Raised when a :class:`Report` contains errors and the pipeline must stop."""

    def __init__(self, report: Report) -> None:
        super().__init__("export aborted:\n" + report.format())
        self.report = report
