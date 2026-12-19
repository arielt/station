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

## DB

## Vault

## Monitor
