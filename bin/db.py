"""Database commands of station: station db <command>."""

from __future__ import annotations

import subprocess
from typing import Any

SUPPORTED_IMAGE_TYPES = ("postgres",)

USAGE = "usage: station db drop <app>"


class DbError(Exception):
    """A user-facing station db failure."""


def run(config: dict[str, Any], environment: str, args: list[str]) -> int:
    if len(args) == 2 and args[0] == "drop":
        return drop(config, environment, args[1])
    raise DbError(USAGE)


def drop(config: dict[str, Any], environment: str, app: str) -> int:
    """Drop the database <project>_<app>_<environment>, closing its connections."""
    if app not in config["apps"]:
        raise DbError(f"unknown application: {app}")
    if not config["db_image"]:
        raise DbError(f"no db in {environment}")
    container = db_container(config, environment)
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


def db_container(config: dict[str, Any], environment: str) -> str:
    """<shared_instance> for a shared db, else <project>-db-<environment>."""
    return config["db_shared"] or f"{config['name']}-db-{environment}"


def database_name(config: dict[str, Any], app: str, environment: str) -> str:
    return f"{config['name']}_{app}_{environment}"


def container_image(container: str) -> str:
    """Image the container was created from: a shared db keeps the image of the
    project that created it, which may differ from station.yaml."""
    try:
        completed = subprocess.run(
            ["docker", "inspect", "--format", "{{.Config.Image}}", container],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise DbError("docker is required") from error
    if completed.returncode != 0:
        raise DbError(f"db container not found: {container}. Run: station deploy")
    return completed.stdout.strip()


def image_type(image: str) -> str:
    """Repository name of an image without registry, namespace, tag or digest:
    docker.io/library/postgres:18 is postgres."""
    name = image.split("@", 1)[0].rsplit("/", 1)[-1].split(":", 1)[0]
    if name not in SUPPORTED_IMAGE_TYPES:
        supported = ", ".join(SUPPORTED_IMAGE_TYPES)
        raise DbError(f"unsupported db image: {image} (supported: {supported})")
    return name


def run_command(command: list[str]) -> int:
    try:
        completed = subprocess.run(command, check=False)
    except FileNotFoundError as error:
        raise DbError(f"{command[0]} is required") from error
    return completed.returncode
