import os, time
import requests
from flask import jsonify
from app import app

REPO = "matthewtrains/game-tracker"
SHA = os.environ.get("GIT_SHA", "dev")
BUILT = os.environ.get("BUILD_DATE", "")
VERSION = os.environ.get("APP_VERSION", "")
_cache = {"t": 0.0, "ttl": 3600, "sha": None}


def latest_published_sha():
    # newest successful image build on main (public GitHub API, cached 1h)
    if time.time() - _cache["t"] < _cache["ttl"]:
        return _cache["sha"]
    sha, ttl = None, 600
    try:
        r = requests.get(
            f"https://api.github.com/repos/{REPO}/actions/workflows/docker.yml/runs",
            params={"status": "success", "branch": "main", "per_page": 1},
            headers={"Accept": "application/vnd.github+json"}, timeout=5)
        runs = r.json().get("workflow_runs", []) if r.status_code == 200 else []
        if runs:
            sha, ttl = runs[0]["head_sha"], 3600
    except Exception:
        pass
    _cache.update(t=time.time(), ttl=ttl, sha=sha)
    return sha


@app.route("/api/version")
def version():
    latest = latest_published_sha()
    known = SHA not in ("", "dev")
    return jsonify(
        sha=SHA[:7] if known else "dev",
        built=BUILT,
        version=VERSION,
        latest=latest[:7] if latest else None,
        update_available=bool(known and latest and latest != SHA),
    )
