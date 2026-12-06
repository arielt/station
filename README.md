# Station

Station is a single node shared infrastructure runtime.

Core rules:
  - Convention over configuration.
  - Environment embedded everywhere. Clear separation and safety. Think about test and development sharing the same database.
  - Multiple apps, shared infrastructure. It is not a single app anymore.

## Installation

```
echo 'export PATH="/path/to/bin/folder:$PATH"' >> ~/.zshrc
```

## Project

To create a Station project, run `station create new_project`. Same command to regenerate existing project.


## Deployment

To deploy a project, run in the project's root folder:
```
STATION_ENV=development station deploy
```
`STATION_ENV` is the environment name. If not specified, defaults to `development`.

List endpoints:
```
STATION_ENV=development station endpoints
STATION_ENV=development
connector          http      http://127.0.0.1:8888
google_sheet_demo  http      http://127.0.0.1:8889
login              http      http://127.0.0.1:8890
vault              http      http://127.0.0.1:8200
db                 postgres  postgres://127.0.0.1:5432
```

Configure secrets in the vault, using vault endpoint.
  - Postgres password: `secret/<project>-db-<environment>/postgres_passwd` or `secret/<shared_instance>/postgres_passwd` in case of DB shared instance.

Check application endpoints.

## Shared instances

The db and the vault can be shared by several station projects (and by all environments of a project). Set `shared_instance` in the `db` or `vault` section of station.yaml:
```
vault:
  image: openbao/openbao:latest
  shared_instance: shared_vault
```
The shared name is used as-is, without project and environment:
  - Container, compose project and docker network: `<shared_instance>`. The network is internal: only projects using the instance join it.
  - Compose file: `deployments/shared/<shared_instance>/docker-compose.yml`. It has no bind mounts, so the instance does not depend on the folder of the project that created it.
  - Host ports: vault `38200`, db `35432`, in every environment.

`station deploy` starts a shared instance if it does not exist, and otherwise leaves it as it is: the first project to create it decides its image.

Secrets in a shared vault keep the usual paths, so projects and environments stay separated. Each project's vault agent creates the approle policies of its own apps.

A shared db takes its password from `secret/<shared_instance>/postgres_passwd` in the project's vault, instead of `secret/<project>-db-<environment>/postgres_passwd`. The databases of the project are created on every deploy by the one-shot `db-init` service.

## Cleanup

To remove all project containers, volumes and unused images, run in the project root:
```
station destroy
```
Shared instances are kept. To also remove the shared instances of the project, with their volumes and networks:
```
station destroy all
```
A shared instance still used by a container of another project, or of another environment, is kept and reported.

## Sample station configuration file

Station configuration file station.yaml is placed in the root of the station project. An example is sample_project/station.yaml

## TODO

  - hot reload in development environment
  - approle_role_id: make it <project>-<application>-<environment>
  - production: pull from the registry: https://oneuptime.com/blog/post/2026-02-08-how-to-use-docker-compose-with-pre-built-images-only/view
  - consider postgres_passwd --> db_passwd
