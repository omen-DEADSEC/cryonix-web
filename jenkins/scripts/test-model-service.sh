#!/usr/bin/env bash
# Model service checks inside its own image (with development tools): ruff, pytest, coverage.
# Writes reports/model-service-tests.xml and reports/model-service-coverage.xml
. "$(dirname "$0")/lib.sh"

root="$(repo_root)"
reports="$(reports_dir)"
id="$(echo "ci-model-${BUILD_TAG:-local}-$$" | tr -c 'a-zA-Z0-9_.\n-' '-')"
image="cryonix-ci/model-test:${id}"
trap 'docker image rm "$image" >/dev/null 2>&1 || true' EXIT

log "Building model service test image"
docker build --pull -q --build-arg REQUIREMENTS=requirements-dev.txt -t "$image" "$root/model-service" >/dev/null

log "ruff, pytest and coverage"
# ruff.toml lives at the repository root, outside the image: mount it so CI uses the project rules
docker run --rm -v "$reports:/reports" -v "$root/ruff.toml:/ruff.toml:ro" -w /app -e COVERAGE_FILE=/reports/.coverage-model "$image" sh -c "
  ruff check --no-cache --config /ruff.toml . && ruff format --no-cache --config /ruff.toml --check . &&
  python -m pytest -p no:cacheprovider -q --junitxml=/reports/model-service-tests.xml \
    --cov=app --cov-report=xml:/reports/model-service-coverage.xml --cov-report=term"

sed -i "s#<source>/app/app</source>#<source>${root}/model-service/app</source>#; s#<source>/app</source>#<source>${root}/model-service</source>#" \
  "$reports/model-service-coverage.xml"
log "Model service tests passed"
