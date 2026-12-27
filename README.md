# Riff Index

Unzip and run `docker compose up -d --build` in this directory on your home server. Open http://localhost:8080 there or http://YOUR-NUC-IP:8080 from a phone on the same trusted network. Replace YOUR-NUC-IP with the server's LAN address. Stop with `docker compose down`. Keep port 8080 private. The server has no accounts or authentication.

For local Python 3.12 use `python -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python server.py`. This listens only on localhost by default.

Search for bands by name. Select a release to read its track list. Use browser Back to return to a band. The logo opens At the Gates. Ratings show the archive's review percentage. Results are limited to the first page supplied by Metal Archives.

This unofficial personal reader requests public pages on demand and caches up to 100 responses in memory for one hour. Photos load directly from Metal Archives. Availability depends on the source's access rules and HTML structure. Respect site terms and avoid bulk use. The footer links back to the source. No affiliation with Encyclopaedia Metallum.

## GitHub Container Registry

Push main to publish latest and a sha-<full commit> tag. Push a v-prefixed tag to publish that version. You can also run Publish Riff Index in Actions. The workflow uses the repository token and tests the Linux amd64 container before pushing.

After the first successful build, replace OWNER with your lowercase GitHub username. For a private package, authenticate Docker to ghcr.io with package read access first.

    docker run -d --restart unless-stopped --name riffindex -p 8080:8080 ghcr.io/OWNER/riffindex:latest

This publishes images only. It does not update running containers.
