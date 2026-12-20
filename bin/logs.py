"""station logs: the logs of an app or infra instance, like docker logs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib import (
    CONTAINER_INFRA_INSTANCES,
    StationError,
    container_name,
    helper_containers,
    instance_containers,
    run_command,
)

USAGE = "usage: station logs <instance> [-f | --follow]"
FOLLOW_FLAGS = ("-f", "--follow")


def parse_args(args: list[str]) -> tuple[str, bool]:
    """Instance name and follow flag; the flag may come before or after the
    name."""
    follow = False
    names = []
    for arg in args:
        if arg in FOLLOW_FLAGS:
            follow = True
        elif arg.startswith("-"):
            raise StationError(f"unknown option: {arg}\n{USAGE}")
        else:
            names.append(arg)
    if len(names) != 1:
        raise StationError(USAGE)
    return names[0], follow


def log_targets(config: dict[str, Any], environment: str) -> dict[str, str]:
    """Container of every name station logs accepts: the instance names of
    station status (main container), the infra instance kinds (db, vault,
    mailer) and the helper containers (vault-agent, db-init)."""
    targets: dict[str, str] = {}
    for instance, container, _ in instance_containers(config, environment):
        targets.setdefault(instance, container)
    for kind in CONTAINER_INFRA_INSTANCES:
        if config[f"{kind}_image"]:
            targets.setdefault(kind, container_name(config, environment, kind))
    for _, helper in helper_containers(config):
        targets[helper] = container_name(config, environment, helper)
    return targets


def run(root: Path, config: dict[str, Any], environment: str, args: list[str]) -> int:
    """Show the logs of the container of an instance."""
    instance, follow = parse_args(args)
    targets = log_targets(config, environment)
    if instance not in targets:
        known = ", ".join(targets) or "none"
        raise StationError(f"unknown instance: {instance} (instances: {known})")
    command = ["docker", "logs"]
    if follow:
        command.append("--follow")
    command.append(targets[instance])
    try:
        return run_command(command)
    except KeyboardInterrupt:
        # Ctrl-C is how --follow ends.
        return 130
