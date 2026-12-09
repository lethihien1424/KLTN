#!/usr/bin/env bash
set -euo pipefail

commit="${1:?Expected a Git commit SHA}"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]]
cd /home/ubuntu/milano-ec2
exec 9>/run/lock/milano-ec2-deploy.lock
flock -n 9

domain="$(sed -n 's/^DOMAIN=//p' deployment/.env)"
[[ "$domain" =~ ^[a-zA-Z0-9.-]+$ ]]
compose=(docker compose --env-file deployment/.env -f docker-compose.production.yml)

stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
curl --fail --silent --show-error --location --max-time 120 \
  "https://codeload.github.com/lethihien1424/KLTN/tar.gz/$commit" -o "$stage/source.tar.gz"
tar -xzf "$stage/source.tar.gz" -C "$stage" --strip-components=1 --wildcards '*/backend'

previous="$(docker image inspect --format '{{.Id}}' milano-production-backend:latest)"
docker build -t "milano-production-backend:$commit" "$stage/backend"
docker tag "milano-production-backend:$commit" milano-production-backend:latest
if ! {
  "${compose[@]}" up -d --no-deps --no-build --wait --wait-timeout 120 backend &&
  curl --fail --silent --show-error --max-time 8 --retry 6 --retry-delay 2 "https://$domain/api/v1/health" |
    python3 -c 'import json,sys; h=json.load(sys.stdin); assert h["database"]=="connected" and h["status"]=="healthy"'
}; then
  docker tag "$previous" milano-production-backend:latest
  "${compose[@]}" up -d --no-deps --no-build --wait --wait-timeout 120 backend
  exit 1
fi
printf '%s\n' "$commit" > deployment/deployed-commit
docker image rm "milano-production-backend:$commit" >/dev/null
