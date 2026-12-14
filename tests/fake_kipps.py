"""In-memory stand-in for the Kipps API, so the flow can be run without keys."""


class FakeKipps:
    def __init__(self):
        self.contacts = {}
        self.calls = []
        self._n = 0

    def create_contact(self, phone, name, tags=(), custom_fields=None, source=None):
        self._n += 1
        cid = f"c{self._n}"
        self.contacts[cid] = {"id": cid, "phone_number": phone, "name": name, "tags": list(tags), "custom_fields": dict(custom_fields or {})}
        self.calls.append(("create_contact", phone, list(tags), dict(custom_fields or {})))
        return self.contacts[cid]

    def update_contact(self, contact_id, **fields):
        rec = self.contacts.get(contact_id)
        if rec is None:
            rec = {"id": contact_id}
            self.contacts[contact_id] = rec
        if "custom_fields" in fields:
            rec.setdefault("custom_fields", {}).update(fields["custom_fields"])
        self.calls.append(("update_contact", contact_id, fields))
        return rec

    def list_campaigns(self):
        self.calls.append(("list_campaigns",))
        return {"results": [{"uuid": "22222222-2222-2222-2222-222222222222", "name": "Existing campaign"}]}

    def create_campaign(self, name, **extra):
        self.calls.append(("create_campaign", name))
        return {"uuid": "33333333-3333-3333-3333-333333333333", "name": name}

    def start_campaign(self, campaign_uuid):
        self.calls.append(("start_campaign", campaign_uuid))
        return {"started": True}

    def push_inbound_lead(self, campaign_uuid, contact):
        self.calls.append(("push_inbound_lead", campaign_uuid, contact))
        return {"ok": True}
