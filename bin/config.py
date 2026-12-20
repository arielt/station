"""station config: the resolved configuration of an environment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lib import StationError

USAGE = "usage: station config"


def parse_args(args: list[str]) -> None:
    if args:
        raise StationError(USAGE)


def run(root: Path, config: dict[str, Any], environment: str, args: list[str]) -> int:
    """Print the configuration; the environment line is a comment, so the
    output stays valid YAML."""
    parse_args(args)
    print(f"# STATION_ENV={environment}\n{config_yaml(config)}", end="")
    return 0


def config_yaml(config: dict[str, Any]) -> str:
    """The resolved configuration of an environment, as station.yaml would
    state it with every default spelled out."""
    lines = [
        f"name: {config['name']}",
        f"description: {json.dumps(config['description'])}",
        "",
        "apps:" if config["apps"] else "apps: {}",
    ]
    for name, app in config["apps"].items():
        lines.append(f"  {name}:")
        if app["git"]:
            lines.append(f"    git: {app['git']}")
        else:
            lines.append(f"    path: {json.dumps(app['path'])}")
        for knob in ("use_db", "use_secrets"):
            lines.append(f"    {knob}: {str(app[knob]).lower()}")
    # In the order of the sections of station.yaml.
    for kind in ("db", "vault", "mailer"):
        if not config[f"{kind}_image"]:
            continue
        lines += ["", f"{kind}:", f"  image: {config[f'{kind}_image']}"]
        if config[f"{kind}_shared"]:
            lines.append(f"  shared_instance: {config[f'{kind}_shared']}")
    lines += ["", "monitor:"]
    lines += [f"  {key}: {str(value).lower()}" for key, value in config["monitor"].items()]
    return "\n".join(lines) + "\n"
