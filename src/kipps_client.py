"""Thin client for the Kipps.AI API, stdlib only.

Endpoints are the documented ones (backend.kipps.ai/api/schema):
  POST /api/v1/contacts/contacts/          create a contact (phone, email, tags, custom fields)
  PATCH /api/v1/contacts/contacts/{id}/    update a contact
  POST /campaign/campaigns/{uuid}/start/   start a campaign
  POST /campaign/webhook/{uuid}/inbound/   inbound lead trigger for a workflow
Auth: "Authorization: Api-Key <key>" header, per docs.kipps.ai/developer-api.
Nothing here sends WhatsApp directly: messages are sent by
the Kipps WhatsApp agent inside the campaign, which is the dual-channel rule.
"""
import json
import os
import urllib.request
import urllib.error

BASE = os.environ.get("KIPPS_API_BASE", "https://api.kipps.ai")


class KippsError(RuntimeError):
    pass


class KippsClient:
    def __init__(self, api_key=None, base=None, timeout=20):
        self.api_key = api_key or os.environ.get("KIPPS_API_KEY", "")
        self.base = (base or BASE).rstrip("/")
        self.timeout = timeout

    def _call(self, method, path, payload=None):
        url = f"{self.base}{path}"
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            # Documented header (docs.kipps.ai/developer-api): "Authorization: Api-Key <key>"
            req.add_header("Authorization", f"Api-Key {self.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                body = r.read().decode()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode()[:400]
            raise KippsError(f"{method} {path} -> {e.code}: {detail}") from e

    def credential_test(self):
        """Cheap check that the key works, without starting a campaign or spending credits."""
        return self._call("GET", "/tenant/credential-test/")

    def create_contact(self, phone, name, tags=(), custom_fields=None, source=None):
        """Create a contact.

        Their API rejects a free-text source ("is not a valid choice") and defaults
        it to CSV, so the lead source belongs in custom_fields instead.
        """
        payload = {
            "phone_number": phone,
            "name": name,
            "tags": list(tags),
            "custom_fields": custom_fields or {},
        }
        if source:
            payload["custom_fields"].setdefault("lead_source", source)
        return self._call("POST", "/api/v1/contacts/contacts/", payload)

    def update_contact(self, contact_id, **fields):
        return self._call("PATCH", f"/api/v1/contacts/contacts/{contact_id}/", fields)

    def list_campaigns(self):
        return self._call("GET", "/campaign/campaigns/")

    @staticmethod
    def safe_campaign_name(name):
        """Their rule: alphanumeric, hyphens and underscores only."""
        import re as _re
        cleaned = _re.sub(r"[^A-Za-z0-9_-]+", "-", name.strip()).strip("-")
        return cleaned or "campaign"

    def create_campaign(self, name, **extra):
        payload = {"name": self.safe_campaign_name(name)}
        payload.update(extra)
        return self._call("POST", "/campaign/campaigns/", payload)

    @staticmethod
    def campaign_window_open(now=None):
        """Campaigns only run 09:00-20:00 Asia/Kolkata, per their API error."""
        from datetime import datetime, timedelta, timezone
        ist = timezone(timedelta(hours=5, minutes=30))
        now = now or datetime.now(ist)
        return 9 <= now.hour < 20

    def start_campaign(self, campaign_uuid, force=False):
        if not force and not self.campaign_window_open():
            raise KippsError(
                "outside the campaign window: Kipps only runs campaigns 09:00-20:00 Asia/Kolkata")
        return self._call("POST", f"/campaign/campaigns/{campaign_uuid}/start/")

    def push_inbound_lead(self, campaign_uuid, contact):
        return self._call("POST", f"/campaign/webhook/{campaign_uuid}/inbound/", contact)

    def lead_status(self, campaign_uuid, search=None):
        q = f"?campaign={campaign_uuid}"
        if search:
            q += f"&search={search}"
        return self._call("GET", f"/campaign/leads/{q}")
