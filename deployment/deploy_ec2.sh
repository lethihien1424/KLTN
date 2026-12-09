#!/usr/bin/env bash
set -euo pipefail

commit="${1:?Expected a Git commit SHA}"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]]
cd /home/ubuntu/milano-ec2
exec 9>/run/lock/milano-ec2-deploy.lock
flock -n 9

domain="$(sed -n 's/^DOMAIN=//p' deployment/.env)"
[[ "$domain" =~ ^[a-zA-Z0-9.-]+$ ]]
base_url="https://$domain"
compose=(docker compose --env-file deployment/.env -f docker-compose.production.yml)

stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
curl --fail --silent --show-error --location --max-time 120 \
  "https://codeload.github.com/lethihien1424/KLTN/tar.gz/$commit" -o "$stage/source.tar.gz"
tar -xzf "$stage/source.tar.gz" -C "$stage" --strip-components=1 --wildcards '*/backend' '*/frontend'
cp frontend/Dockerfile.production frontend/Caddyfile "$stage/frontend/"

previous_backend="$(docker image inspect --format '{{.Id}}' milano-production-backend:latest)"
previous_web="$(docker image inspect --format '{{.Id}}' milano-production-web:latest)"
docker build -t "milano-production-backend:$commit" "$stage/backend"
docker build -t "milano-production-web:$commit" --build-arg "VITE_API_URL=$base_url" \
  -f "$stage/frontend/Dockerfile.production" "$stage/frontend"

docker tag "milano-production-backend:$commit" milano-production-backend:latest
docker tag "milano-production-web:$commit" milano-production-web:latest
if ! {
  "${compose[@]}" up -d --no-deps --no-build --wait --wait-timeout 120 backend web &&
  curl --fail --silent --show-error --max-time 8 --retry 6 --retry-delay 2 \
    "$base_url/login" >/dev/null &&
  curl --fail --silent --show-error --max-time 8 --retry 6 --retry-delay 2 \
    "$base_url/api/v1/health" |
    python3 -c 'import json,sys; h=json.load(sys.stdin); sys.exit(0 if h.get("database")=="connected" and h.get("status")=="healthy" else 1)'
}; then
  docker tag "$previous_backend" milano-production-backend:latest
  docker tag "$previous_web" milano-production-web:latest
  "${compose[@]}" up -d --no-deps --no-build --wait --wait-timeout 120 backend web
  exit 1
fi
printf '%s\n' "$commit" > deployment/deployed-commit
docker image rm "milano-production-backend:$commit" "milano-production-web:$commit" >/dev/null
