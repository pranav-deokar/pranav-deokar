# Engineering studio

The profile is a generated publication: original vector artwork, a Python build, a public GitHub API snapshot, and a WebGL companion site. No third-party stats-image service is required.

## Build

On Ubuntu with Python 3.12 and DejaVu fonts installed:

```sh
python -m pip install fonttools uharfbuzz
python scripts/studio_build.py --offline
python scripts/studio_test.py
```

The default build refreshes GitHub REST/GraphQL data, shapes and outlines typography with HarfBuzz/FontTools, validates SVGs, updates the annual heatmaps and rewrites the README from the template. `--no-outline` keeps native SVG text for local development. The build uses only public repository metadata and selected project commits; it excludes forks and the profile repo from language/star totals. It does not estimate contribution counts. API failures preserve available cached values.

## Hosting

Settings → Pages → Build and deployment → Source → GitHub Actions. Run **Refresh engineering studio**, then **Publish interactive studio** if the automatic deployment did not run. A read-only optional repository secret named `PROFILE_TOKEN` may be needed if the default GitHub Actions token cannot query public contribution history. Never put tokens in source code.

The companion site uses pinned Three.js modules via jsDelivr; a blocked CDN or WebGL still leaves accessible textual content. The first public snapshot contains verified selected-project commits and public repository count only; calendar and language data require a successful API refresh. Project art is illustrative, not live telemetry.

Edit `studio/art/` or `studio/README.template.md`, not generated SVGs. Previous profile art is preserved.
