"""station status: the app and infra instances of an environment, like docker ps."""

from __future__ import annotations

import subprocess

COLUMNS = ("INSTANCE", "CONTAINER", "STATUS", "CREATED", "ENDPOINTS")
# Longer content is trimmed; the last column is never trimmed.
MAX_WIDTHS = (24, 48, 32, 24)
TAB = 8


class StatusError(Exception):
    """A user-facing station status failure."""


def run(instances: list[tuple[str, str, list[str]]]) -> int:
    """Print one row per container: (instance, container, endpoints) as
    station expects them, status and creation time as docker reports them."""
    containers = docker_containers()
    rows = [COLUMNS]
    for instance, container, endpoints in instances:
        status, created = containers.get(container, ("not created", "-"))
        rows.append((instance, container, status, created, ", ".join(endpoints) or "-"))
    for line in format_rows(rows):
        print(line, flush=True)
    return 0


def format_rows(rows: list[tuple[str, ...]]) -> list[str]:
    """Align columns with tabs: a column spans the tab stops its widest cell
    needs, up to MAX_WIDTHS; a longer cell is trimmed with an ellipsis."""
    widths = [
        min(max(len(row[index]) for row in rows), limit)
        for index, limit in enumerate(MAX_WIDTHS)
    ]
    # Column width in whole tab stops, with at least one tab after a cell.
    stops = [width // TAB + 1 for width in widths]
    lines = []
    for row in rows:
        cells = []
        for cell, width, stop in zip(row, widths, stops):
            if len(cell) > width:
                cell = cell[: width - 1] + "\u2026"
            cells.append(cell + "\t" * (stop - len(cell) // TAB))
        cells.append(row[-1])
        lines.append("".join(cells))
    return lines


def docker_containers() -> dict[str, tuple[str, str]]:
    """Status and creation time ("2 hours ago") of every container, running
    or not, by name."""
    try:
        completed = subprocess.run(
            [
                "docker",
                "ps",
                "--all",
                "--format",
                "{{.Names}}\t{{.Status}}\t{{.RunningFor}}",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise StatusError("docker is required") from error
    if completed.returncode != 0:
        raise StatusError(completed.stderr.strip() or "docker ps failed")
    containers = {}
    for line in completed.stdout.splitlines():
        name, status, created = line.split("\t", 2)
        containers[name] = (status, created)
    return containers
