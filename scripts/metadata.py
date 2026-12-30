"""Validate Portarium game data and update the generated README caption."""
import argparse
import json
import os
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urljoin

CONFIG = Path("web/portarium.json")


def validate(data):
    for key in ("title", "genre", "engine", "game_files", "description",
                "image_alt", "screenshot_alt", "screenshot", "launcher"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"{CONFIG}: missing {key}")
    if not isinstance(data.get("year"), int) or not 1900 <= data["year"] <= 2100:
        raise ValueError("Expected a four-digit game year")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(png|webp)", data["screenshot"]):
        raise ValueError("Expected a screenshot filename from the gallery")
    if not re.fullmatch(r"\./|(?:[A-Za-z0-9_-]+/)+", data["launcher"]):
        raise ValueError("Use ./ or a relative directory for launcher")
    return data


def repository():
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    remote = subprocess.check_output(["git", "remote", "get-url", "origin"], text=True)
    return re.split(r"github\.com[:/]", remote.strip())[-1].removesuffix(".git")


def published(data, repo, base):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo):
        raise ValueError("Expected owner/repository")
    return dict(data, repository=repo, site_url=base, launcher_url=urljoin(base, data["launcher"]),
                preview_url=urljoin(base, "social-preview.png"))


def readme(source, game):
    play = escape(game["launcher_url"])
    site = escape(game["site_url"])
    caption = escape("{year} · {genre} · {engine} · {game_files}".format(**game))
    preview = (f'<p align="center">\n  <a href="{play}"><img src="assets/social-preview.png" '
               f'alt="{escape(game["image_alt"])}" width="800"></a><br>\n'
               f'  <sub>{caption}</sub>\n</p>')
    source, count = re.subn(
        r'<p align="center">\s*<a href="[^"]+"><img src="assets/social-preview.png"[^>]+>'
        r'</a>(?:<br>\s*<sub>[^<]*</sub>)?\s*</p>', lambda _: preview, source)
    if count != 1:
        raise ValueError("Expected one README preview block")
    source = re.sub(r'href="[^"]+">Play in your browser', f'href="{play}">Play in your browser', source)
    source = re.sub(r'href="[^"]+">Site</a>', f'href="{site}">Site</a>', source)
    return re.sub(r'\[launcher\]\(https://[^)]+\)', f'[launcher]({play})', source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    repo = repository()
    owner, name = repo.split("/")
    base = args.base_url or f"https://{owner.lower()}.github.io/{name}/"
    path = Path("README.md")
    original = path.read_text()
    updated = readme(original, published(validate(json.loads(CONFIG.read_text())), repo, base.rstrip("/") + "/"))
    if args.check and original != updated:
        raise SystemExit("Run metadata.py to refresh README.md")
    if not args.check:
        path.write_text(updated)
