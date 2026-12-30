"""Describe the caller's checkout independently of upstream engine releases."""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def write_build_info(site, repository, branch, sdk):
    info = {
        "project": repository.split("/")[-1],
        "version": git("describe", "--tags", "--always", "--match", "web-v*", "--abbrev=8"),
        "commit": git("rev-parse", "--short=8", "HEAD"),
        "branch": branch,
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "emscripten": sdk,
    }
    (Path(site) / "build.json").write_text(json.dumps(info, indent=2) + "\n")
    print(f"{info['project']} {info['version']} ({info['branch']}, Emscripten {sdk})")


if __name__ == "__main__":
    write_build_info(sys.argv[1], os.environ["GITHUB_REPOSITORY"],
                     os.environ["GITHUB_REF_NAME"], os.environ["EMSDK_VERSION"])
