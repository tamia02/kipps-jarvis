"""Deterministic qualification rules for the Sales track (WhatsApp lead-to-booking).

Every decision here is a plain rule, no model call, so the same answers always
produce the same outcome and the demo can be reproduced.
"""
from dataclasses import dataclass, field
from typing import Optional

IN_SCOPE_SERVICES = {"catalog", "quote_desk", "automation", "website"}
READY_TIMELINES = {"now", "this_month"}
BUDGET_BANDS = {"under_10k", "10k_25k", "25k_50k", "50k_plus", "unknown"}
BUDGET_OK = {"10k_25k", "25k_50k", "50k_plus"}
HUMAN_WORDS = {"human", "person", "call me", "insaan", "baat karni hai", "talk to someone"}


@dataclass
class Answers:
    service: str = ""
    budget: str = "unknown"
    timeline: str = ""
    city: str = ""
    language: str = "en"
    notes: str = ""


@dataclass
class Decision:
    outcome: str  # book | nurture | escalate | decline
    reasons: list = field(default_factory=list)
    next_step: str = ""
    language: str = "en"


def wants_human(text: str) -> bool:
    low = (text or "").lower()
    return any(w in low for w in HUMAN_WORDS)


def decide(a: Answers) -> Decision:
    reasons = []
    service = (a.service or "").strip().lower()
    budget = (a.budget or "unknown").strip().lower()
    timeline = (a.timeline or "").strip().lower()

    in_scope = service in IN_SCOPE_SERVICES
    budget_ok = budget in BUDGET_OK
    ready = timeline in READY_TIMELINES

    if not in_scope:
        reasons.append("service outside what the studio builds")
        return Decision("escalate", reasons, "hand to a human with the transcript", a.language)

    if budget == "under_10k":
        reasons.append("budget below the smallest build")
        return Decision("nurture", reasons, "send the pricing guide and follow up in 72h", a.language)

    if budget == "unknown":
        reasons.append("budget not stated yet")
        return Decision("nurture", reasons, "ask for a budget range, follow up in 48h", a.language)

    if in_scope and budget_ok and ready:
        reasons.append("in scope, budget confirmed, ready now")
        return Decision("book", reasons, "offer the next three slots in chat", a.language)

    reasons.append("in scope and budget confirmed, not ready yet")
    return Decision("nurture", reasons, "send the case study and follow up in 72h", a.language)


def decide_with_reply(a: Answers, reply_text: str) -> Decision:
    """A reply that asks for a human always wins over the rule outcome."""
    if wants_human(reply_text):
        return Decision("escalate", ["lead asked for a person"], "hand to a human with the transcript", a.language)
    return decide(a)
