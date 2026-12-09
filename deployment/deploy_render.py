"""Deploy the tested Git commit and verify the public Render services."""

import argparse
import json
import os
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


RENDER_API = "https://api.render.com/v1"
PENDING_STATUSES = {
    "created", "queued", "build_in_progress", "pre_deploy_in_progress", "update_in_progress",
}
RETRYABLE_HTTP_STATUSES = {408, 429, 500, 502, 503, 504}


def required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Missing GitHub Actions configuration: {name}")
    return value


def public_origin(name):
    value = required_env(name).rstrip("/")
    url = urlsplit(value)
    if not url.hostname or value != f"https://{url.hostname}":
        raise ValueError(f"{name} must be a public HTTPS origin, for example https://example.onrender.com")
    return value


def render_request(api_key, path, payload=None):
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    with urlopen(Request(RENDER_API + path, data=data, headers=headers), timeout=30) as response:
        return json.load(response)


def wait_until(check, timeout, interval, label):
    deadline = time.monotonic() + timeout
    while True:
        try:
            if check():
                return
        except HTTPError as error:
            if error.code not in RETRYABLE_HTTP_STATUSES:
                raise
        except (URLError, TimeoutError):
            pass
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(f"Timed out waiting for {label}")
        time.sleep(min(interval, remaining))


def deploy(api_key, label, service_id, commit):
    path = f"/services/{service_id}/deploys"
    deploy_id = render_request(api_key, path, {"commitId": commit})["id"]
    deploy_path = f"{path}/{deploy_id}"
    print(f"{label}: started {deploy_id} for {commit}", flush=True)
    last_status = None

    def is_live():
        nonlocal last_status
        result = render_request(api_key, deploy_path)
        status = result["status"]
        if status != last_status:
            print(f"{label}: {status}", flush=True)
            last_status = status
        if status == "live":
            if result.get("commit", {}).get("id") != commit:
                raise RuntimeError(f"{label}: Render reports a different live commit for {deploy_id}")
            return True
        if status not in PENDING_STATUSES:
            raise RuntimeError(f"{label}: Render deployment {deploy_id} ended with status {status}")
        return False

    wait_until(is_live, timeout=900, interval=10, label=f"{label} deployment {deploy_id}")


def check_service(api_key, service_id, name, service_type):
    service = render_request(api_key, f"/services/{service_id}")
    if (service.get("name"), service.get("type"), service.get("branch")) != (name, service_type, "main"):
        raise RuntimeError(f"Expected Render service {name} ({service_type}) linked to main")
    auto_deploy = service.get("autoDeployTrigger")
    if auto_deploy is None:
        auto_deploy = "off" if service.get("autoDeploy") == "no" else None
    if auto_deploy != "off":
        raise RuntimeError(f"Turn Auto-Deploy Off for {name} in Render before deploying from GitHub Actions")
    print(f"{name}: service, branch and Auto-Deploy verified", flush=True)


def list_deploys(api_key, service_id, statuses):
    query = urlencode({"limit": 1, "status": sorted(statuses)}, doseq=True)
    return render_request(api_key, f"/services/{service_id}/deploys?{query}")


def check_idle(api_key, service_id, name):
    if list_deploys(api_key, service_id, PENDING_STATUSES):
        raise RuntimeError(f"{name} already has a Render deploy in progress. Wait for it to finish and rerun.")


def confirm_live(api_key, service_id, name, commit):
    deploys = list_deploys(api_key, service_id, {"live"})
    if not deploys or deploys[0]["deploy"].get("commit", {}).get("id") != commit:
        raise RuntimeError(f"{name} does not report {commit} as the live commit")
    print(f"{name}: confirmed live at {commit}", flush=True)


def backend_healthy(backend_url):
    with urlopen(f"{backend_url}/api/v1/health", timeout=15) as response:
        health = json.load(response)
    return health.get("status") == "healthy" and health.get("database") == "connected"


def frontend_ready(frontend_url):
    pages = []
    for path in ("/", "/dashboard/ton-kho"):
        with urlopen(frontend_url + path, timeout=15) as response:
            if response.headers.get_content_type() != "text/html":
                return False
            pages.append(response.read())
    index, deep_link = pages
    return b'id="root"' in index and index == deep_link


def check_cors(backend_url, frontend_url):
    request = Request(
        f"{backend_url}/api/auth/login",
        method="OPTIONS",
        headers={
            "Origin": frontend_url,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    with urlopen(request, timeout=15) as response:
        if response.headers.get("Access-Control-Allow-Origin") != frontend_url:
            raise RuntimeError("CORS preflight did not allow the configured frontend origin")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Check the running release without triggering a deploy")
    args = parser.parse_args()
    api_key = required_env("RENDER_API_KEY")
    commit = required_env("GITHUB_SHA")
    backend_id = required_env("RENDER_BACKEND_SERVICE_ID")
    frontend_id = required_env("RENDER_FRONTEND_SERVICE_ID")
    backend_url = public_origin("RENDER_BACKEND_URL")
    frontend_url = public_origin("RENDER_FRONTEND_URL")
    if not all(re.fullmatch(r"srv-[a-z0-9]+", service_id) for service_id in (backend_id, frontend_id)):
        raise ValueError("Render service IDs must have the form srv-...")
    if backend_id == frontend_id or backend_url == frontend_url:
        raise ValueError("Configure distinct Render services and URLs for backend and frontend")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("GITHUB_SHA must be a full commit SHA")

    check_service(api_key, backend_id, "milano-coffee-api", "web_service")
    check_service(api_key, frontend_id, "milano-coffee", "static_site")
    if not args.verify_only:
        check_idle(api_key, frontend_id, "milano-coffee")
        check_idle(api_key, backend_id, "milano-coffee-api")
        deploy(api_key, "Backend", backend_id, commit)
    wait_until(lambda: backend_healthy(backend_url), timeout=120, interval=5, label="API health")
    check_cors(backend_url, frontend_url)
    if not args.verify_only:
        check_idle(api_key, frontend_id, "milano-coffee")
        deploy(api_key, "Frontend", frontend_id, commit)
    wait_until(lambda: frontend_ready(frontend_url), timeout=120, interval=5, label="frontend SPA")
    confirm_live(api_key, backend_id, "milano-coffee-api", commit)
    confirm_live(api_key, frontend_id, "milano-coffee", commit)
    print("Render verification passed: matching deployments, PostgreSQL health, CORS and SPA rewrite.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        sys.exit(f"Render deploy or smoke check failed with HTTP {error.code} at {error.url}")
    except (KeyError, RuntimeError, ValueError, URLError, TimeoutError) as error:
        sys.exit(f"Render deploy or smoke check failed: {error}")
