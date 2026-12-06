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

Configure platform secrets in the vault, using vault endpoint.
  - Postgres password: `secret/<project>-platform-<environment>/postgres_passwd`

Check application endpoints.

## Cleanup

To remove all project containers, volumes and unused images, run in the project root:
```
station destroy
```

## Sample station configuration file

Station configuration file station.yaml is placed in the root of the station project. An example is sample_project/station.yaml

## TODO

  - make db and vault re-usable accross projects - meaning sharing the network
  - hot reload in development environment
  - approle_role_id: make it <project>-<application>-<environment>
  - production: pull from the registry: https://oneuptime.com/blog/post/2026-02-08-how-to-use-docker-compose-with-pre-built-images-only/view
