# Station spec options

## Applications

Each key of `apps` is an application name: lowercase with underscores.

```
apps:
  login:
    path: apps/login
    use_db: true
    use_secrets: true
  site:
    git: https://github.com/example/site.git
```

| Knob | Default | Description |
|---|---|---|
| `path` | | Source folder of the application, relative to the folder of `station.yaml`, or absolute. Set either `path` or `git`. |
| `git` | | https URL of a git repository. It is cloned into `apps/<application>` on deploy, if that folder does not exist. Set either `path` or `git`. |
| `use_db` | `false` | Give the application the db: it joins the db network, the database `<project>_<application>_<environment>` is created for it, it gets `PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE` in its environment and the keys of the db vault path (`db_password`) in `/run/secrets`. With `false` the application cannot reach the db. |
| `use_secrets` | `false` | Render the keys of vault path `secret/<project>-<application>-<environment>` into files `/run/secrets/<key>`. With `false` the vault agent does not read that path. |

Applications do not access the vault themselves: the vault agent renders secrets into the `/run/secrets` folder of the application container, a read-only tmpfs mount. An application with neither `use_db` nor `use_secrets` gets no `/run/secrets` mount.

Host ports are given in the order of `apps`, starting from 8888 in development, 18888 in test and 28888 in production.

## Infra instances

A station project runs two kinds of instances:
  - App instances: one per application in `apps`.
  - Infra instances: `db`, `vault`, `mailer` and `monitor`, which serve the app instances.

An infra instance is deployed only if station.yaml has its section, in the base configuration or in an environment section (see [Environments](#environments)). The sections of `db`, `vault` and `mailer` accept:

| Knob | Default | Description |
|---|---|---|
| `image` | see below | Docker image of the infra instance. |
| `shared_instance` | | Name of a shared infra instance, used as-is for its container, compose project and network. Without it the infra instance belongs to the project environment: container `<project>-<infra instance>-<environment>`. |

`monitor` has knobs of its own, see [Monitor](#monitor).

## DB

Default image: `postgres:18`. Needed by applications with `use_db: true`. The db takes its password from the vault, so it needs a `vault` section too.

## Vault

Default image: `openbao/openbao:latest`. Needed by the db and by applications with `use_secrets: true`.

## Mailer

Default image: `axllent/mailpit:latest`. A [Mailpit](https://mailpit.axllent.org) infra instance for local development: it captures the mail sent by the applications and shows it in its web UI. Mail is never delivered.

```
environments:
  development:
    mailer:
      image: axllent/mailpit:latest
```

Every application of an environment with a mailer gets:

| Variable | Value |
|---|---|
| `SMTP_HOST` | `mailer`, or `<shared_instance>` for a shared mailer |
| `SMTP_PORT` | `1025` |

No authentication or TLS is required; any credentials are accepted. Host ports, listed by `station endpoints`:

| Environment | Web UI | SMTP |
|---|---|---|
| development | `8025` | `1025` |
| test | `18025` | `11025` |
| production | `28025` | `21025` |
| shared infra instance | `38025` | `31025` |

The mailer is a development tool: define it in the environments that need it, rather than in the base configuration, so it is not deployed in production by accident.

## Monitor

| Knob | Default | Description |
|---|---|---|
| `agent` | `false` | Monitoring agent. |
| `hub` | `false` | Monitoring hub. |

Both are written to the `x-station-monitor` extension of the generated compose files. Without a `monitor` section both are `false`.

## Environments

The `environments` section holds environment-specific configuration: infra instances that exist only in some environments, or are configured differently in them. Its keys are `development`, `test` and `production`.

```
db:
  image: postgres:18
  shared_instance: shared_db

vault:
  image: openbao/openbao:latest

environments:
  development:
    mailer:
      image: axllent/mailpit:latest
  production:
    db:
      shared_instance: ""
```

Here every environment has the db and the vault; the db is shared, except in production, which has a db of its own. Only development has a mailer.

Each environment starts from the base configuration (everything outside `environments`) and applies its own section on top:

| In an environment section | Effect |
|---|---|
| `<infra instance>:` with knobs | The knobs are merged over the base section of the infra instance, key by key. Without a base section, the infra instance exists only in this environment. |
| `<infra instance>: false` | The infra instance is not deployed in this environment; for `monitor`, both knobs are `false`. |
| `<knob>: ""` | Clears a knob, e.g. `shared_instance: ""` makes a shared infra instance a project one. |
| `apps: {<app>: {use_db: …, use_secrets: …}}` | Changes the knobs of an application. |

Applications are the same in every environment: an environment cannot add, remove or move one (`path`, `git`), because their order gives their host ports. `name` and `description` cannot be set per environment.

The resolved configuration of an environment is checked as a whole: e.g. an application with `use_db: true` in an environment without a db is an error. To see it, with every default:
```
STATION_ENV=production station config
```

A shared infra instance used by several environments must be configured the same way in all of them.
