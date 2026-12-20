#!/bin/sh

# Watchdog for an app container.
# STATION_HOT_RELOAD=true (station deploy --watch): the app source is mounted,
# and the app runs its dev script, if it has one, instead of http.

has_script() {
    node -e "process.exit(JSON.parse(require('fs').readFileSync('package.json', 'utf8')).scripts?.[process.argv[1]] ? 0 : 1)" "$1"
}

# Run npm install on startup for the sake of platform-sensitive packages.
# With a mounted source, npm ci leaves the host's package-lock.json alone.
if [ "${STATION_HOT_RELOAD:-}" = true ] && [ -f package-lock.json ]; then
    npm ci
else
    npm install
fi

# execute migrations once database is up
npm run create
until npm run migrate
do
npm run create
done

run_script=http
if [ "${STATION_HOT_RELOAD:-}" = true ]; then
    if has_script dev; then
        run_script=dev
    else
        echo "No dev script in package.json: running http without hot reload." >&2
    fi
fi

while true; do
    npm run "$run_script"
    echo "Process exited with code $?.  Respawning.." >&2
    sleep 1
done
