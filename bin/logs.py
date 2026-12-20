"""station logs: the logs of an app or infra instance, like docker logs."""

from __future__ import annotations

from lib import StationError, run_command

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


def run(targets: dict[str, str], args: list[str]) -> int:
    """Show the logs of the container of an instance; targets maps every
    name an instance can be given by to its container."""
    instance, follow = parse_args(args)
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
