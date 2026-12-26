"""Small, deterministic tools for inspecting plain-text application logs."""

from dataclasses import asdict, dataclass
import re


_LEVEL_PATTERN = re.compile(
    r"\b(CRITICAL|FATAL|ERROR|WARN|WARNING|INFO|DEBUG|TRACE)\b",
    re.IGNORECASE,
)
_ERROR_HINT_PATTERN = re.compile(r"\b(exception|traceback)\b", re.IGNORECASE)


@dataclass(frozen=True)
class LogEntry:
    """One non-empty log line with its source line number and detected level."""

    line_number: int
    level: str
    message: str


def parse_log_lines(log_text: str) -> list[LogEntry]:
    """Parse non-empty lines and detect a standard log level when present."""
    entries = []
    for line_number, raw_line in enumerate(log_text.splitlines(), start=1):
        message = raw_line.strip()
        if not message:
            continue

        match = _LEVEL_PATTERN.search(message)
        level = match.group(1).upper() if match else "UNKNOWN"
        if level == "WARN":
            level = "WARNING"
        entries.append(LogEntry(line_number, level, message))
    return entries


def summarize_log_levels(entries: list[LogEntry]) -> dict[str, object]:
    """Count parsed entries by level and report the number of error entries."""
    counts: dict[str, int] = {}
    for entry in entries:
        counts[entry.level] = counts.get(entry.level, 0) + 1

    error_count = sum(
        count for level, count in counts.items() if level in {"ERROR", "FATAL", "CRITICAL"}
    )
    return {
        "parsed_entries": len(entries),
        "level_counts": dict(sorted(counts.items())),
        "error_count": error_count,
    }


def find_error_lines(entries: list[LogEntry]) -> list[dict[str, object]]:
    """Return entries marked as errors or containing exception/traceback hints."""
    return [
        asdict(entry)
        for entry in entries
        if entry.level in {"ERROR", "FATAL", "CRITICAL"}
        or _ERROR_HINT_PATTERN.search(entry.message)
    ]
