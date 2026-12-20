"""station deploy: deploy the project of an environment."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from lib import (
    StationError,
    app_build_paths,
    compose_file,
    compose_string,
    has_project_services,
    run_command,
    shared_compose_file,
    shared_instances,
    template_sections,
    with_generated_banner,
    write_file,
)

USAGE = "usage: station deploy [-w | --watch]"
WATCH_FLAGS = ("-w", "--watch")


def parse_args(args: list[str]) -> bool:
    """Whether to deploy with --watch."""
    if args not in ([], *([flag] for flag in WATCH_FLAGS)):
        raise StationError(USAGE)
    return bool(args)


def run(root: Path, config: dict[str, Any], environment: str, args: list[str]) -> int:
    """Deploy the shared infra instances, then the project of the environment."""
    watch = parse_args(args)
    compose_path = compose_file(root, environment)
    if watch and environment != "development":
        raise StationError("station deploy --watch runs only with STATION_ENV=development")
    ensure_sources(root, config)
    compose_files = ["-f", str(compose_path)]
    if watch:
        # Written at deploy time: git apps are cloned only by ensure_sources.
        watch_path = compose_path.with_name("docker-compose.watch.yml")
        watch_yaml = watch_compose_yaml(root, config)
        if watch_yaml:
            write_file(watch_path, watch_yaml)
            compose_files += ["-f", str(watch_path)]
        else:
            watch_path.unlink(missing_ok=True)
            print("station: no Node.js apps to watch", file=sys.stderr, flush=True)
    for kind, shared_instance in shared_instances(config):
        code = deploy_shared(root, kind, shared_instance)
        if code != 0:
            return code
    if not has_project_services(config):
        print(f"nothing to deploy for {config['name']} ({environment})", flush=True)
        return 0
    mode = ", watch" if len(compose_files) > 2 else ""
    print(f"deploying {config['name']} ({environment}{mode})", flush=True)
    return run_command(
        [
            "docker",
            "compose",
            *compose_files,
            "up",
            "--detach",
            "--build",
            "--remove-orphans",
        ]
    )


def deploy_shared(root: Path, kind: str, shared_instance: str) -> int:
    """Start a shared instance, leaving it alone if it already exists: it may
    have been created by another project."""
    print(f"deploying shared {kind} {shared_instance}", flush=True)
    return run_command(
        [
            "docker",
            "compose",
            "-f",
            str(shared_compose_file(root, shared_instance)),
            "up",
            "--detach",
            "--no-recreate",
        ]
    )


def ensure_sources(root: Path, config: dict[str, Any]) -> None:
    missing = []
    for name, app in config["apps"].items():
        if app["git"]:
            continue
        if not (root / app["path"]).is_dir():
            missing.append(f"  {name}: {app['path']}")
    if missing:
        raise StationError("app path not found:\n" + "\n".join(missing))

    for name, app in config["apps"].items():
        if not app["git"]:
            continue
        directory = root / app["path"]
        if directory.exists():
            if not directory.is_dir():
                raise StationError(f"{name}: {app['path']} is not a directory")
            continue
        directory.parent.mkdir(parents=True, exist_ok=True)
        print(f"cloning {name}")
        code = run_command(["git", "clone", "--", app["git"], str(directory)])
        if code != 0:
            raise StationError(f"{name}: git clone failed")


def watch_compose_yaml(root: Path, config: dict[str, Any]) -> str:
    """Override for station deploy --watch that mounts the source of every
    Node.js app (one with a package.json); empty when there is none."""
    sections = template_sections("docker", "docker-compose.watch.yml")
    services = []
    for name, app in config["apps"].items():
        if not (root / app["path"] / "package.json").is_file():
            continue
        context, _ = app_build_paths(root, app["path"])
        services.append(
            sections["WATCH_SERVICE_TEMPLATE"]
            .replace("@APP_MOUNT@", compose_string(f"{context}:/usr/src/app"))
            .replace("@APP@", name)
        )
    if not services:
        return ""
    return with_generated_banner(sections["BODY"] + "".join(services))
