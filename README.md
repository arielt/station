# Station

Station is a single node shared infrastructure runtime for web applications.

Core rules:
  - Convention over configuration.
  - Environment embedded everywhere.
  - Multiple apps, shared infrastructure.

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

### Hot reload

To work on Node.js apps (apps with a `package.json`) with hot reload, run in development:
```
station deploy --watch
```
Each Node.js app runs from its source folder, mounted into the container, instead of the source copied into the image; `node_modules` stays in the container. If the app's `package.json` has a `dev` script, it runs instead of `http`, e.g.:
```
"dev": "node --watch src/server.js"
```
Without a `dev` script the app runs `http` from the mounted source, without reload. Restart the container after a change to `package.json`, or to run migrations again. `station deploy` switches the apps back to their images.

Show the app and infra instances of the environment, with their containers and endpoints:
```
STATION_ENV=development station status
STATION_ENV=development
INSTANCE		CONTAINER					STATUS				CREATED		ENDPOINTS
google_sheet_demo	sample_project-google_sheet_demo-development	Up 15 minutes			15 minutes ago	http://127.0.0.1:8888
login			sample_project-login-development		Up 15 minutes			15 minutes ago	http://127.0.0.1:8889
shared_vault		shared_vault					Up 3 days (healthy)		10 days ago	http://127.0.0.1:38200
shared_vault		sample_project-vault-agent-development		Up 15 minutes			15 minutes ago	-
shared_db		shared_db					Up 3 days			10 days ago	postgres://127.0.0.1:35432
shared_db		sample_project-db-init-development		Exited (0) 15 minutes ago	15 minutes ago	-
shared_mailer		shared_mailer					Up 49 minutes (healthy)		49 minutes ago	http://127.0.0.1:38025, smtp://127.0.0.1:31025
```
Columns are aligned with tabs; a long value is trimmed with `…`. STATUS and CREATED come from docker; a container that does not exist is `not created`. The helper containers of the project (`vault-agent`, `db-init`) are listed under their infra instance. `monitor` has no container.

Show the logs of an instance, by its name in `station status`; `-f` or `--follow` follows them, until Ctrl-C:
```
station logs login
station logs shared_db -f
```
An infra instance is also accepted by its kind (`db`, `vault`, `mailer`), and the helper containers by `vault-agent` and `db-init`.

List endpoints:
```
STATION_ENV=development station endpoints
STATION_ENV=development
google_sheet_demo  http      http://127.0.0.1:8888
login              http      http://127.0.0.1:8889
shared_vault       http      http://127.0.0.1:38200
shared_db          postgres  postgres://127.0.0.1:35432
```

Configure secrets in the vault, using vault endpoint.
  - Application secrets: `secret/<project>-<application>-<environment>/<key>`, for applications with `use_secrets: true`. Applications do not access the vault: the vault agent renders every key into a file `/run/secrets/<key>` of the application container, together with the db password for applications with `use_db: true`. See [doc/STATION.md](doc/STATION.md).
  - Postgres password: `secret/<project>-db-<environment>/db_password` or `secret/<shared_instance>/db_password` in case of a shared db.

Check application endpoints.

## Mailer

A [Mailpit](https://mailpit.axllent.org) instance captures the mail sent by the applications, for local development. Define it in the environments that need it:
```
environments:
  development:
    mailer:
      image: axllent/mailpit:latest
```
Applications get `SMTP_HOST` and `SMTP_PORT`; the captured mail is shown in the web UI listed by `station endpoints`. See [Mailer](doc/STATION.md#mailer).

## Environments

The `environments` section of station.yaml holds environment-specific configuration, merged over the rest of station.yaml: e.g. a mailer only in development, or a db of its own in production. An infra instance (`db`, `vault`, `mailer`, `monitor`) is deployed only where its section is present. `station config` shows the resolved configuration of `STATION_ENV`. See [Environments](doc/STATION.md#environments).

## Shared infra instances

The db, the vault and the mailer can be shared by several station projects (and by all environments of a project). Set `shared_instance` in the `db`, `vault` or `mailer` section of station.yaml:
```
vault:
  image: openbao/openbao:latest
  shared_instance: shared_vault
```
The shared name is used as-is, without project and environment:
  - Container, compose project and docker network: `<shared_instance>`. The network is internal: only projects using the instance join it.
  - Compose file: `deployments/shared/<shared_instance>/docker-compose.yml`. It has no bind mounts, so the instance does not depend on the folder of the project that created it.
  - Host ports: vault `38200`, db `35432`, mailer `38025` (web UI) and `31025` (SMTP), in every environment.

`station deploy` starts a shared infra instance if it does not exist, and otherwise leaves it as it is: the first project to create it decides its image.

Secrets in a shared vault keep the usual paths, so projects and environments stay separated.

A shared db takes its password from `secret/<shared_instance>/db_password` in the project's vault, instead of `secret/<project>-db-<environment>/db_password`. The databases of the project are created on every deploy by the one-shot `db-init` service.

## Cleanup

To remove all project containers, volumes and unused images, run in the project root:
```
station destroy
```
Shared infra instances are kept. To also remove the shared infra instances of the project, with their volumes and networks:
```
station destroy --all
```
A shared infra instance still used by a container of another project, or of another environment, is kept and reported.

To drop the database `<project>_<app>_<environment>` of an application, closing its open connections:
```
STATION_ENV=development station db drop <app>
```
It runs in the project's db container, or in the shared db instance. Only postgres images are supported.

## Sample station configuration file

Station configuration file station.yaml is placed in the root of the station project. An example is sample_project/station.yaml

## TODO

  - separate commands to different scripts
  - remove endpoints command
  - production: pull from the registry: https://oneuptime.com/blog/post/2026-02-08-how-to-use-docker-compose-with-pre-built-images-only/view
