# Portarium Pages

Shared GitHub Actions for Portarium browser ports. Each port owns its build,
Pages environment and deployment history. This repository also contains
the [SVG logo](assets/portarium.svg) and [PNG avatar](assets/portarium.png).

## Standard Emscripten build

Select **GitHub Actions** as the publishing source in the port's Pages settings.
Add the following file as `.github/workflows/pages.yml` in the port. Replace
`REVISION` with the full commit SHA of an approved revision of this repository.

```yaml
name: Pages
on:
  push:
    branches: ['**']
  workflow_dispatch:

jobs:
  pages:
    if: github.ref_name == github.event.repository.default_branch
    permissions:
      contents: read
      pages: write
      id-token: write
    uses: portarium/.github/.github/workflows/pages-emscripten.yml@REVISION
```

The workflow checks out the port and the shared actions separately. The
actions and nested deployment workflow follow the selected workflow revision.
The build gets read-only access to repository contents. Only the deployment
job gets Pages and OIDC write permissions. GitHub checks the caller's permission
ceiling even when `deploy: false`.

| Input | Default | Purpose |
| --- | --- | --- |
| `build-target` | `web-dist` | Single Make target |
| `output-dir` | `out/dist/web` | Public directory inside the checkout |
| `emsdk-version` | `7.0.5` | Emscripten release |
| `fetch-depth` | `0` | Full history for release tags |
| `cache-path`, `cache-key` | empty | Optional extra dependency cache. Set both together. |
| `deploy` | `true` | Set to false to build and upload with a placeholder URL and skip deployment |

Only the default branch builds and deploys. Pushes to tags do not trigger Pages.
1oom uses the same target on master with a checksum-keyed SoundFont cache.
The landing page gets the metadata. The nested `play/` launcher stays untouched.

## Port versions

The prepare-pages action writes `build.json` in the site root with the repository
name, port version, short commit, branch, UTC build time and Emscripten version.
Use a full checkout for `git describe --tags --always --match 'web-v*' --abbrev=8`.
Before the first port release the version is the short commit. A release like
`web-v0.1.0` becomes `web-v0.1.0-1-g12345678` one commit later.
Upstream version tags and engine cache keys stay independent of the port version.
Custom build jobs should pass `emsdk-version` to prepare-pages when overriding
the default SDK, even on a cache hit.

## Custom builds

Heroes III and Space Rangers can keep their own tests, compilers, caches and
packaging. Use the following components at the same revision.

1. Run `portarium/.github/actions/setup-emsdk@REVISION` when compilation is needed.
   Its optional input is `version`.
2. Assemble the site. Run `portarium/.github/actions/prepare-pages@REVISION`
   with `path: out/site`. Pass `base-url` only to override Pages discovery.
3. Run `portarium/.github/actions/upload-pages@REVISION` with the same `path`.
4. Call `portarium/.github/.github/workflows/deploy-pages.yml@REVISION` as a
   separate job with `needs: build`, `pages: write` and `id-token: write`.
   Restrict deployment to trusted pushes and manual runs. Keep the port's
   concurrency group. The deployment returns `page-url`.

## Site preparation

The port supplies `assets/social-preview.png` and a built `index.html` with
a title. Use a dedicated output directory without symlinks. Each catalog port maintains `web/portarium.json` in its checkout.

```json
{
  "title": "Fallout",
  "year": 1997,
  "genre": "RPG",
  "engine": "Fallout Community Edition",
  "launcher": "./",
  "game_files": "Fallout installation folder",
  "screenshot": "fallout.webp",
  "screenshot_alt": "Dialogue in the wasteland",
  "description": "Play Fallout in your browser using your own game files.",
  "image_alt": "Fallout dialogue in a browser beside the Portarium logo"
}
```

Use `play/` for a nested launcher. The screenshot filename refers to the
gallery's `art/` directory. An optional `social_title` overrides the title
for link previews. During deployment the workflow validates the launcher
and publishes `portarium.json` with the repository name and resolved URLs.
The gallery and preview renderer consume that file.

Run `python3 /path/to/.github/scripts/metadata.py` in a port checkout to
refresh its README links and caption. Use `--check` to check for drift or
`--base-url` for a custom Pages domain. Regenerate after a transfer.

The script copies the preview, writes canonical, Open Graph and Twitter tags,
and adds the Portarium favicon if the game has none. It preserves the page
title and engine URLs. It updates the known root worker cache keys in
`sw.js` and `isolation.js` using a digest of the final HTML. Unknown root
worker formats stop the build. The social preview in GitHub
repository settings is uploaded separately.

## Verification

Run `python3 -m unittest discover -s tests -v` with Python 3.10 or newer.
To check a local build, run the following from a port checkout.

```sh
python3 /path/to/.github/scripts/prepare-pages.py out/dist/web https://preview.invalid/port/
```

The test workflow builds a tiny C program with Emscripten using the fixture
Makefile on pushes to main and manual runs. It uploads a Pages artifact with
deployment disabled. Pull requests run the Python tests only.
