"""Shared Flask entry point for Riff Index."""
import re

from flask import Flask, jsonify, request
from patchright.sync_api import Error as BrowserError, TimeoutError as BrowserTimeoutError

from server import ArchiveHTTPError, details, full_comment, search

app = Flask(__name__, static_folder="public", static_url_path="/public")
PAGE = re.compile(r'/(bands/[^/?#]+|albums/[^/?#]+/[^/?#]+)/[0-9]+')


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/snapshot.json")
def snapshot():
    return app.send_static_file("snapshot.json")


@app.get("/api")
def api():
    query = request.args.get("q", "").strip()
    path = request.args.get("p", "")
    try:
        if 1 <= len(query) <= 100:
            result = search(query)
        elif len(path) < 800 and PAGE.fullmatch(path):
            if path.startswith('/bands/') and request.args.get('notes') == 'full':
                result = dict(band_comment=full_comment(path))
            else:
                result = details(path)
        else:
            return jsonify(error="Invalid search or archive path"), 400
    except ArchiveHTTPError as error:
        d = error.diagnostics
        return jsonify(error=f"Metal Archives returned HTTP {d['status']}. {d['reason']}.",
                       diagnostics=d), 502, {"Cache-Control": "no-store"}
    except BrowserTimeoutError:
        return jsonify(error="Metal Archives timed out."), 504
    except BrowserError:
        app.logger.warning("Archive network failure")
        return jsonify(error="The server could not reach Metal Archives."), 502
    except (ValueError, KeyError, IndexError, TypeError):
        app.logger.warning("Archive parsing failed")
        return jsonify(error="Unexpected data from Metal Archives."), 502

    response = jsonify(result)
    if not isinstance(result, dict) or result.get("albums", []) is not None:
        response.headers["Vercel-CDN-Cache-Control"] = "public, s-maxage=300"
    return response
