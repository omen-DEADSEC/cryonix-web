#!/usr/bin/env bash
# Backend checks inside the same image the app runs in (with development tools added):
# ruff lint + format check, pytest against a temporary PostGIS, coverage.
# Writes reports/backend-tests.xml (JUnit), reports/backend-coverage.xml, reports/backend-audit.json
. "$(dirname "$0")/lib.sh"

root="$(repo_root)"
reports="$(reports_dir)"
id="ci-backend-${BUILD_TAG:-local}-$$"
id="$(echo "$id" | tr -c 'a-zA-Z0-9_.\n-' '-')"
network="$id"
db="${id}-db"
image="cryonix-ci/backend-test:${id}"

cleanup() {
  # -v: also the database's data volume, otherwise every run leaves one on the server's disk
  docker rm -f -v "$db" >/dev/null 2>&1 || true
  docker network rm "$network" >/dev/null 2>&1 || true
  docker image rm "$image" >/dev/null 2>&1 || true
}
trap cleanup EXIT

log "Building backend test image"
docker build --pull -q --build-arg REQUIREMENTS=local -t "$image" "$root/backend" >/dev/null

log "Starting temporary PostGIS"
docker network create "$network" >/dev/null
docker run -d --name "$db" --network "$network" \
  -e POSTGRES_DB=cryonix -e POSTGRES_USER=cryonix -e POSTGRES_PASSWORD=ci-only \
  "$POSTGIS_IMAGE" >/dev/null
# Asked over TCP on purpose: while the image sets itself up it runs a first server that answers
# only on the local socket and then restarts. Only the final server answers on 127.0.0.1.
database_ready() { docker exec "$db" pg_isready -h 127.0.0.1 -U cryonix -d cryonix >/dev/null 2>&1; }
for _ in $(seq 1 60); do
  if database_ready; then break; fi
  sleep 2
done
if ! database_ready; then
  docker logs --tail 30 "$db" >&2 || true
  die "PostGIS did not start (its last messages are above)"
fi

run_in_image() {
  docker run --rm --network "$network" \
    -e DJANGO_SETTINGS_MODULE=config.settings.local \
    -e DJANGO_SECRET_KEY=ci-only -e DJANGO_ALLOWED_HOSTS=localhost,testserver \
    -e POSTGRES_DB=cryonix -e POSTGRES_USER=cryonix -e POSTGRES_PASSWORD=ci-only \
    -e POSTGRES_HOST="$db" -e POSTGRES_PORT=5432 \
    -e MODEL_SERVICE_URL=http://127.0.0.1:9 \
    -e COVERAGE_FILE=/reports/.coverage-backend \
    -v "$reports:/reports" -v "$root/ruff.toml:/ruff.toml:ro" -w /app "$image" sh -c "$1"
}

log "ruff lint and format check"
# Project rules from the repository root (ruff.toml is outside the image)
run_in_image "ruff check --no-cache --config /ruff.toml . && ruff format --no-cache --config /ruff.toml --check ."

log "pytest with coverage"
run_in_image "cd /app && coverage run --rcfile=/dev/null --source=/app \
  --omit='*/migrations/*,*/tests/*,/app/manage.py,/app/conftest.py,/app/config/asgi.py,/app/config/wsgi.py' \
  -m pytest --junitxml=/reports/backend-tests.xml \
  && coverage xml -o /reports/backend-coverage.xml && coverage report"

# Inside the container files are under /app; SonarQube needs them relative to backend/
sed -i -E "s#<source>[^<]*</source>#<source>${root}/backend</source>#; s#filename=\"/app/#filename=\"#g" \
  "$reports/backend-coverage.xml"
log "Backend tests passed"
