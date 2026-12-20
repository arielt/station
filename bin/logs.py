"""station logs: the logs of an app or infra instance, like docker logs."""

from __future__ import annotations

import subprocess

USAGE = "usage: station logs <instance> [-f | --follow]"
FOLLOW_FLAGS = ("-f", "--follow")


class LogsError(Exception):
    """A user-facing station logs failure."""


def parse_args(args: list[str]) -> tuple[str, bool]:
    """Instance name and follow flag; the flag may come before or after the
    name."""
    follow = False
    names = []
    for arg in args:
        if arg in FOLLOW_FLAGS:
            follow = True
        elif arg.startswith("-"):
            raise LogsError(f"unknown option: {arg}\n{USAGE}")
        else:
            names.append(arg)
    if len(names) != 1:
        raise LogsError(USAGE)
    return names[0], follow


def run(targets: dict[str, str], args: list[str]) -> int:
    """Show the logs of the container of an instance; targets maps every
    name an instance can be given by to its container."""
    instance, follow = parse_args(args)
    if instance not in targets:
        known = ", ".join(targets) or "none"
        raise LogsError(f"unknown instance: {instance} (instances: {known})")
    command = ["docker", "logs"]
    if follow:
        command.append("--follow")
    command.append(targets[instance])
    try:
        return subprocess.run(command, check=False).returncode
    except FileNotFoundError as error:
        raise LogsError("docker is required") from error
    except KeyboardInterrupt:
        # Ctrl-C is how --follow ends.
        return 130
