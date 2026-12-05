import base64
import hashlib
import html
import json
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/youtube.upload"
CLIENT_SECRET_PATH = Path(__file__).with_name("client_secret.json")
TIMEOUT_SECONDS = 300


def _load_client_config(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "installed" in data:
        return data["installed"]
    if "web" in data:
        return data["web"]
    raise ValueError("Unsupported client_secret.json format (expected 'installed' or 'web').")


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _exchange_code(cfg: dict, code: str, redirect_uri: str, code_verifier: str) -> dict:
    payload = urllib.parse.urlencode({
        "code": code,
        "client_id": cfg["client_id"],
        "client_secret": cfg["client_secret"],
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
        "code_verifier": code_verifier,
    }).encode("utf-8")
    req = urllib.request.Request(
        cfg.get("token_uri", "https://oauth2.googleapis.com/token"),
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Token exchange failed ({e.code}): {body}") from e


def main() -> int:
    if not CLIENT_SECRET_PATH.exists():
        print(f"Error: {CLIENT_SECRET_PATH} not found.", file=sys.stderr)
        return 1

    cfg = _load_client_config(CLIENT_SECRET_PATH)
    state = secrets.token_urlsafe(24)
    code_verifier, code_challenge = _pkce_pair()
    result: dict[str, str | None] = {"code": None, "error": None}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path not in ("", "/"):
                self.send_response(404)
                self.end_headers()
                return

            params = urllib.parse.parse_qs(parsed.query)
            if "error" in params:
                result["error"] = params["error"][0]
                msg = f"Authorization failed: {html.escape(result['error'])}"
                status = 400
            elif params.get("state", [None])[0] != state:
                result["error"] = "Invalid OAuth state parameter."
                msg = "Invalid OAuth state parameter."
                status = 400
            elif "code" in params:
                result["code"] = params["code"][0]
                msg = "Authorization successful! You can close this tab and return to your terminal."
                status = 200
            else:
                result["error"] = "Missing authorization code."
                msg = "Missing authorization code."
                status = 400

            body = f"<html><body><h2>{msg}</h2></body></html>".encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), CallbackHandler)
    server.timeout = TIMEOUT_SECONDS
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}"

    auth_params = urllib.parse.urlencode({
        "client_id": cfg["client_id"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    })
    auth_uri = cfg.get("auth_uri", "https://accounts.google.com/o/oauth2/auth")
    auth_url = f"{auth_uri}?{auth_params}"

    print(f"Listening on {redirect_uri}", flush=True)
    print(f"AUTH_URL={auth_url}", flush=True)
    webbrowser.open(auth_url)

    deadline = time.monotonic() + TIMEOUT_SECONDS
    while result["code"] is None and result["error"] is None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        server.timeout = remaining
        server.handle_request()

    server.server_close()

    if result["error"]:
        print(f"Error: {result['error']}", file=sys.stderr)
        return 1
    if not result["code"]:
        print("Error: Timed out waiting for Google OAuth authorization.", file=sys.stderr)
        return 1

    tokens = _exchange_code(cfg, result["code"], redirect_uri, code_verifier)
    refresh_token = tokens.get("refresh_token")
    if not refresh_token:
        print("Error: No refresh_token returned by Google.", file=sys.stderr)
        print(json.dumps(tokens, indent=2), file=sys.stderr)
        return 1

    print("\n=== YouTube OAuth Credentials ===", flush=True)
    print(f"CLIENT_ID={cfg['client_id']}", flush=True)
    print(f"CLIENT_SECRET={cfg['client_secret']}", flush=True)
    print(f"REFRESH_TOKEN={refresh_token}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
