"""Database commands of station: station db <command>."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib import StationError, command_output, container_name, run_command

SUPPORTED_IMAGE_TYPES = ("postgres",)

USAGE = "usage: station db drop <app>"


def parse_args(args: list[str]) -> str:
    """The application of station db drop <app>."""
    if len(args) != 2 or args[0] != "drop":
        raise StationError(USAGE)
    return args[1]


def run(root: Path, config: dict[str, Any], environment: str, args: list[str]) -> int:
    return drop(config, environment, parse_args(args))


def drop(config: dict[str, Any], environment: str, app: str) -> int:
    """Drop the database <project>_<app>_<environment>, closing its connections."""
    if app not in config["apps"]:
        raise StationError(f"unknown application: {app}")
    if not config["db_image"]:
        raise StationError(f"no db in {environment}")
    container = container_name(config, environment, "db")
    image_type(container_image(container))
    database = database_name(config, app, environment)
    print(f"dropping database {database} in {container}", flush=True)
    return run_command(
        [
            "docker",
            "exec",
            container,
            "psql",
            "-U",
            "postgres",
            "-c",
            f"DROP DATABASE {database} WITH (FORCE)",
        ]
    )


def database_name(config: dict[str, Any], app: str, environment: str) -> str:
    return f"{config['name']}_{app}_{environment}"


def container_image(container: str) -> str:
    """Image the container was created from: a shared db keeps the image of the
    project that created it, which may differ from station.yaml."""
    output = command_output(
        ["docker", "inspect", "--format", "{{.Config.Image}}", container],
        failure=f"db container not found: {container}. Run: station deploy",
    )
    return output.strip()


def image_type(image: str) -> str:
    """Repository name of an image without registry, namespace, tag or digest:
    docker.io/library/postgres:18 is postgres."""
    name = image.split("@", 1)[0].rsplit("/", 1)[-1].split(":", 1)[0]
    if name not in SUPPORTED_IMAGE_TYPES:
        supported = ", ".join(SUPPORTED_IMAGE_TYPES)
        raise StationError(f"unsupported db image: {image} (supported: {supported})")
    return name
