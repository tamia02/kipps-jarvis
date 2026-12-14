"""Inbound webhook receiver for the Kipps workflow node.

Kipps posts one contact object (or a list, or {"contacts": [...]}) to
/campaign/webhook/{campaign_uuid}/inbound/. Point that node at this server, or
let this server receive WhatsApp-side events and forward them into the campaign.
Run: KIPPS_CAMPAIGN_UUID=... python -m src.webhook_server
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from .flow import SalesFlow
from .kipps_client import KippsClient
from .store import Store

CAMPAIGN = os.environ.get("KIPPS_CAMPAIGN_UUID", "")
STORE_PATH = os.environ.get("KIPPS_STORE", "/tmp/kipps-jarvis-store.json")


class Handler(BaseHTTPRequestHandler):
    flow = None

    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.path.startswith("/inbound"):
            return self._json(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw)
        except Exception:
            return self._json(400, {"error": "bad json"})

        if isinstance(data, dict) and "contacts" in data:
            contacts = data["contacts"]
        else:
            contacts = data
        if isinstance(contacts, dict):
            contacts = [contacts]
        if not isinstance(contacts, list) or not contacts:
            return self._json(400, {"error": "expected a contact object or a list"})

        results = []
        for c in contacts:
            phone = c.get("phone_number") or c.get("phone") or ""
            name = c.get("name") or ""
            text = c.get("message") or c.get("text") or ""
            language = c.get("language") or "en"
            if not phone:
                results.append({"error": "missing phone_number"})
                continue
            results.append(self.flow.inbound(phone, name, text, language=language))
        return self._json(200, {"handled": len(results), "results": results})

    def do_GET(self):
        return self._json(200, {"ok": True, "campaign": CAMPAIGN})


def serve(port=8080):
    flow = SalesFlow(KippsClient(), Store(STORE_PATH), campaign_uuid=CAMPAIGN)
    Handler.flow = flow
    print(f"listening on :{port}, campaign {CAMPAIGN or '(unset)'}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    serve(int(os.environ.get("PORT", "8080")))
