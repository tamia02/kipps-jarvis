"""JSON-file store: leads, messages, bookings, scheduled tasks."""
import json, os, tempfile


class Store:
    def __init__(self, path=None):
        self.path = path or os.path.join(tempfile.gettempdir(), "kipps-jarvis-store.json")
        self.data = {"leads": {}, "messages": [], "bookings": {}, "tasks": [], "escalations": []}
        if os.path.exists(self.path):
            try:
                self.data.update(json.load(open(self.path)))
            except Exception:
                pass

    def save(self):
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2, default=str)

    def put_lead(self, phone, lead):
        self.data["leads"][phone] = lead
        self.save()

    def get_lead(self, phone):
        return self.data["leads"].get(phone)

    def log_message(self, phone, body, at, kind="outbound"):
        self.data["messages"].append({"phone": phone, "body": body, "at": at, "kind": kind})
        self.save()

    def messages_for(self, phone):
        return [m for m in self.data["messages"] if m["phone"] == phone]

    def put_booking(self, phone, booking):
        self.data["bookings"][phone] = booking
        self.save()

    def add_task(self, phone, kind, due_at, payload=None):
        self.data["tasks"].append({"phone": phone, "kind": kind, "due_at": due_at, "payload": payload or {}, "done": False})
        self.save()

    def due_tasks(self, now_iso):
        return [t for t in self.data["tasks"] if not t["done"] and t["due_at"] <= now_iso]

    def escalate(self, phone, reason, transcript):
        self.data["escalations"].append({"phone": phone, "reason": reason, "transcript": transcript})
        self.save()
