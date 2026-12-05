#!/usr/bin/env python3
"""Deploy worker.js to the monroe-mi-budget Cloudflare Worker script.

Auth comes from the registered custom.cloudflare connection via the surrogate
exchange — the real token value is never read, printed, or placed in an env
var or file. Only api.cloudflare.com is contacted; redirects are refused.
"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ACCOUNT_ID = "2e3271c5dba2a0059c3b88d1160b83b3"
API = "https://api.cloudflare.com/client/v4"
SCRIPT = "monroe-mi-budget"
WORKER = os.path.expanduser(
    "~/workspace/deploy-review/monroe-mi-budget/worker.js")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")


def main():
    with open(WORKER, "rb") as f:
        body = f.read()
    print(f"uploading {WORKER} ({len(body)} bytes)")
    req = urllib.request.Request(
        f"{API}/accounts/{ACCOUNT_ID}/workers/scripts/{SCRIPT}",
        method="PUT")
    req.data = body
    req.add_header("Content-Type", "application/javascript")
    add_surrogate_to_request(req, "custom.cloudflare",
                             allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as resp:
            code = resp.status
            parsed = read_json_response(resp)
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            parsed = read_json_response(e)
        except Exception:
            parsed = None
    print(f"HTTP {code}")
    if isinstance(parsed, dict):
        print(json.dumps(parsed, indent=2)[:800])
    if code != 200 or not (isinstance(parsed, dict) and parsed.get("success")):
        print("FAIL: worker script upload did not succeed")
        return 1
    result = parsed.get("result") or {}
    print(f"script: {result.get('id')}")
    print(f"modified: {result.get('modified_on')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
