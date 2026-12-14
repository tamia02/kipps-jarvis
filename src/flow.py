"""The Jarvis for Sales flow: SAVE, ACTION, FOLLOW-UP, with human escalation.

SAVE      inbound lead is written to Kipps Contacts (tags + custom fields)
ACTION    the WhatsApp agent qualifies with a decision rule, then offers slots
FOLLOW-UP confirmation, a reminder a day before, one nudge if the lead goes quiet
ESCALATE  a lead asking for a person, or an out-of-scope request, goes to a human
          with the whole transcript attached
"""
from datetime import datetime, timedelta, timezone

from . import messages
from .booking import Booking, next_slots
from .qualify import Answers, decide_with_reply, wants_human

IST = timezone(timedelta(hours=5, minutes=30))
QUESTIONS = ["service", "budget", "timeline"]


def now_iso():
    return datetime.now(IST).isoformat(timespec="seconds")


class SalesFlow:
    def __init__(self, client, store, campaign_uuid, clock=None, push_to_campaign=True):
        self.client = client
        self.store = store
        self.campaign_uuid = campaign_uuid
        self.clock = clock or now_iso
        # When a campaign uuid is configured, a new lead is also pushed into the
        # Kipps campaign so the WhatsApp agent there can talk to it. That is the
        # dual-channel wiring: Contacts holds the record, the campaign holds the chat.
        self.push_to_campaign = bool(push_to_campaign and campaign_uuid)

    # ---------- SAVE ----------
    def inbound(self, phone, name, text, language="en", source="whatsapp"):
        lead = self.store.get_lead(phone) or {
            "phone": phone,
            "name": name,
            "language": language,
            "source": source,
            "answers": {},
            "stage": "new",
            "contact_id": None,
            "created_at": self.clock(),
        }
        lead["language"] = language or lead.get("language", "en")
        lead["last_inbound"] = text
        if lead["stage"] == "new":
            saved = self.client.create_contact(
                phone=phone,
                name=name,
                tags=["whatsapp-lead", "jarvis-sales"],
                custom_fields={"source": source, "language": lead["language"], "stage": "new"},
            )
            lead["contact_id"] = (saved or {}).get("id")
            if self.push_to_campaign:
                try:
                    self.client.push_inbound_lead(self.campaign_uuid, {
                        "phone_number": phone,
                        "name": name,
                        "message": text,
                        "language": lead["language"],
                    })
                    lead["campaign_pushed"] = True
                except Exception as exc:  # the conversation continues even if the push fails
                    lead["campaign_pushed"] = False
                    lead["campaign_push_error"] = str(exc)[:200]
            lead["stage"] = "asked_service"
            self.store.log_message(phone, text, self.clock(), kind="inbound")
            reply = messages.t("ask_service", lead["language"], name=name)
            self.store.log_message(phone, reply, self.clock())
            self.store.put_lead(phone, lead)
            return {"reply": reply, "stage": lead["stage"], "saved": True}

        self.store.log_message(phone, text, self.clock(), kind="inbound")
        result = self.answer(phone, text)
        self.store.put_lead(phone, lead)
        return result

    # ---------- ACTION ----------
    def answer(self, phone, text):
        lead = self.store.get_lead(phone)
        stage = lead["stage"]

        if wants_human(text):
            return self.escalate(phone, "lead asked for a person")

        if stage == "asked_service":
            lead["answers"]["service"] = self._parse_service(text)
            lead["stage"] = "asked_budget"
            reply = messages.t("ask_budget", lead["language"])
        elif stage == "asked_budget":
            lead["answers"]["budget"] = self._parse_budget(text)
            lead["stage"] = "asked_timeline"
            reply = messages.t("ask_timeline", lead["language"])
        elif stage == "asked_timeline":
            lead["answers"]["timeline"] = self._parse_timeline(text)
            decision = decide_with_reply(Answers(**lead["answers"]), text)
            lead["decision"] = {"outcome": decision.outcome, "reasons": decision.reasons, "next_step": decision.next_step}
            if decision.outcome == "book":
                slots = next_slots(count=3)
                lead["stage"] = "offer"
                lead["offered_slots"] = [s.start_iso for s in slots]
                labels = "; ".join(f"{i+1}) {s.label}" for i, s in enumerate(slots))
                reply = messages.t("offer_slots", lead["language"], slots=labels)
            elif decision.outcome == "escalate":
                self.store.log_message(phone, messages.t("escalate_lead", lead["language"]), self.clock())
                return self.escalate(phone, "; ".join(decision.reasons))
            else:
                lead["stage"] = "nurture"
                self._schedule(phone, "nurture_followup", hours=72)
                reply = messages.t("nurture", lead["language"])
        elif stage == "offer":
            choice = self._parse_choice(text, lead.get("offered_slots", []))
            if not choice:
                reply = messages.t("offer_slots", lead["language"], slots="; ".join(lead.get("offered_slots", [])))
            else:
                slot = datetime.fromisoformat(choice)
                booking = Booking(
                    phone=phone,
                    name=lead["name"],
                    slot_iso=slot.isoformat(),
                    slot_label=slot.strftime("%a %d %b, %I:%M %p IST"),
                    created_at=self.clock(),
                )
                self.store.put_booking(phone, booking.as_dict())
                remind_at = slot - timedelta(hours=24)
                floor = datetime.now(IST) + timedelta(hours=1)
                if remind_at < floor:
                    remind_at = floor
                self._schedule(phone, "reminder", at=remind_at, payload={"slot": booking.slot_label})
                self._schedule(phone, "no_reply_followup", hours=24)
                lead["stage"] = "booked"
                self.client.update_contact(
                    lead.get("contact_id") or phone,
                    custom_fields={"stage": "booked", "slot": booking.slot_iso, "service": lead["answers"].get("service", "")},
                )
                reply = messages.t("booked", lead["language"], slot=booking.slot_label)
        else:
            reply = messages.t("ask_service", lead["language"], name=lead["name"])

        self.store.log_message(phone, reply, self.clock())
        lead["updated_at"] = self.clock()
        return {"reply": reply, "stage": lead["stage"], "decision": lead.get("decision")}

    # ---------- FOLLOW-UP ----------
    def tick(self, now=None):
        now = now or self.clock()
        sent = []
        for task in self.store.due_tasks(now):
            lead = self.store.get_lead(task["phone"]) or {"language": "en", "name": ""}
            if task["kind"] == "reminder":
                body = messages.t("reminder", lead.get("language", "en"), slot=task["payload"].get("slot", ""))
            elif task["kind"] in ("nurture_followup", "no_reply_followup"):
                body = messages.t("followup", lead.get("language", "en"))
            else:
                body = messages.t("followup", lead.get("language", "en"))
            self.store.log_message(task["phone"], body, now)
            task["done"] = True
            sent.append({"phone": task["phone"], "kind": task["kind"], "body": body})
        self.store.save()
        return sent

    # ---------- ESCALATION ----------
    def escalate(self, phone, reason):
        lead = self.store.get_lead(phone) or {"language": "en", "name": ""}
        transcript = self.store.messages_for(phone)
        self.store.escalate(phone, reason, transcript)
        reply = messages.t("escalate_lead", lead.get("language", "en"))
        self.store.log_message(phone, reply, self.clock())
        lead["stage"] = "escalated"
        self.store.put_lead(phone, lead)
        return {"reply": reply, "stage": "escalated", "escalation": {"reason": reason, "messages": len(transcript)}}

    # ---------- helpers ----------
    def _schedule(self, phone, kind, hours=None, at=None, payload=None):
        due = at.isoformat() if at else (datetime.now(IST) + timedelta(hours=hours or 0)).isoformat(timespec="seconds")
        self.store.add_task(phone, kind, due, payload)

    @staticmethod
    def _parse_service(text):
        low = (text or "").lower()
        for key, words in {
            "catalog": ["catalog", "catalogue", "website", "site"],
            "quote_desk": ["quote", "quotation", "estimate"],
            "automation": ["automation", "automate", "workflow", "agent"],
            "website": ["landing", "web page"],
        }.items():
            if any(w in low for w in words):
                return key
        return low.strip() or "unknown"

    @staticmethod
    def _parse_budget(text):
        low = (text or "").lower().replace(",", "").replace("₹", "")
        if "under" in low or "kam" in low or "less" in low:
            return "under_10k"
        if "50k" in low or "50000" in low or "50 k" in low:
            return "50k_plus"
        if "25k" in low or "25000" in low:
            return "25k_50k"
        if "10k" in low or "10000" in low:
            return "10k_25k"
        return "unknown"

    @staticmethod
    def _parse_timeline(text):
        low = (text or "").lower()
        if any(w in low for w in ["now", "abhi", "asap", "immediately"]):
            return "now"
        if any(w in low for w in ["month", "mahine", "weeks", "week"]):
            return "this_month"
        return "later"

    @staticmethod
    def _parse_choice(text, offered):
        low = (text or "").strip()
        if low in ("1", "2", "3") and offered:
            idx = int(low) - 1
            if 0 <= idx < len(offered):
                return offered[idx]
        for iso in offered:
            slot = datetime.fromisoformat(iso)
            if slot.strftime("%d %b").lower() in low.lower() or slot.strftime("%a").lower() in low.lower():
                return iso
        return None
