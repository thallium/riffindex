# Riff Index

Unzip and run `docker compose up -d --build` in this directory on your home server. Open http://localhost:8080 there or http://YOUR-NUC-IP:8080 from a phone on the same trusted network. Replace YOUR-NUC-IP with the server's LAN address. Stop with `docker compose down`. Keep port 8080 private. The server has no accounts or authentication.

For local Python 3.12 use `python -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/flask --app app run --port 8080`. This listens only on localhost by default.

Search for bands by name. Select a release to read its track list. Use browser Back to return to a band. The logo opens At the Gates. Ratings show the archive's review percentage. Results are limited to the first page supplied by Metal Archives.

This unofficial personal reader requests public pages on demand and caches up to 100 responses in memory for one hour. Photos load directly from Metal Archives. Availability depends on the source's access rules and HTML structure. Respect site terms and avoid bulk use. The footer links back to the source. No affiliation with Encyclopaedia Metallum.

## GitHub Container Registry

Push main to publish latest and a sha-<full commit> tag. Push a v-prefixed tag to publish that version. You can also run Publish Riff Index in Actions. The workflow uses the repository token and tests Linux amd64 and arm64 containers on native runners before publishing a shared tag. Docker automatically selects the host architecture.

After the first successful build, replace OWNER with your lowercase GitHub username. For a private package, authenticate Docker to ghcr.io with package read access first.

    docker run -d --restart unless-stopped --name riffindex -p 8080:8080 ghcr.io/OWNER/riffindex:latest

This publishes images only. It does not update running containers.

## Vercel

Import thallium/riffindex from GitHub. Select Flask, keep the repository root and default build settings, and deploy. No environment variables or container registry credentials are needed. For personal use, restrict deployment access if available on your plan.

Vercel loads app.py, serves public/index.html, and can cache successful API responses for five minutes. The one-hour Python cache is local to each warm instance. To check deployment, search for At the Gates and open an album. A 502 indicates a failed archive lookup. Check the function logs for upstream errors.
