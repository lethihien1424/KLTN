#!/usr/bin/env bash
set -euo pipefail

commit="${1:?Expected a Git commit SHA}"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]]
exec 9>/run/lock/milano-frontend-deploy.lock
flock -n 9
home=/home/ubuntu/milano-frontend
cd "$home/web"
hostname="$(awk 'NR == 1 { print $1 }' "$home/Caddyfile")"
[[ "$hostname" =~ ^[a-zA-Z0-9.-]+$ ]]
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
curl --fail --silent --show-error --location --max-time 120 \
  "https://codeload.github.com/lethihien1424/KLTN/tar.gz/$commit" -o "$stage/source.tar.gz"
tar -xzf "$stage/source.tar.gz" -C "$stage" --strip-components=1 --wildcards '*/frontend'
docker run --rm --mount "type=bind,source=$stage/frontend,target=/app" \
  -w /app -e VITE_API_URL=/ -e NODE_OPTIONS=--max-old-space-size=1536 \
  node:22-alpine sh -ec 'npm ci && npm run build'
test -s "$stage/frontend/dist/index.html"
release="$(mktemp -d "releases/$commit.XXXXXX")"
chmod 0755 "$release"
cp -a "$stage/frontend/dist/." "$release/"

previous="$(readlink current)"
activate() {
  ln -sfn "$1" .current-next
  mv -Tf .current-next current
}
activate "$release"
if ! curl --fail --silent --show-error --max-time 10 "https://$hostname/login" >/dev/null ||
   ! curl --fail --silent --show-error --max-time 10 "https://$hostname/api/v1/health" |
     python3 -c 'import json,sys; h=json.load(sys.stdin); assert h["status"]=="healthy" and h["database"]=="connected"'; then
  activate "$previous"
  exit 1
fi
printf 'Activated frontend %s\n' "$commit"
