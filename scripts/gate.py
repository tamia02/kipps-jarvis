"""The 15 December gate: prove the four calls the build depends on.

Run with KIPPS_API_KEY and KIPPS_CAMPAIGN_UUID set:
    python3 scripts/gate.py

Each step prints PASS, FAIL or SKIP with the API's own answer. Nothing is
invented: if a call fails, the failure is the result.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.kipps_client import KippsClient, KippsError

TEST_PHONE = os.environ.get("GATE_PHONE", "+919000000999")
CAMPAIGN = os.environ.get("KIPPS_CAMPAIGN_UUID", "")


def step(name, fn):
    try:
        out = fn()
        print(f"PASS  {name}: {str(out)[:300]}")
        return out
    except KippsError as e:
        print(f"FAIL  {name}: {e}")
    except Exception as e:
        print(f"FAIL  {name}: {type(e).__name__}: {e}")
    return None


def main():
    if not os.environ.get("KIPPS_API_KEY"):
        print("SKIP  no KIPPS_API_KEY in the environment")
        return 1
    c = KippsClient()
    step("credential test", lambda: c.credential_test())
    contact = step("create contact", lambda: c.create_contact(
        TEST_PHONE, "Gate Test", tags=["gate-test"], custom_fields={"source": "gate", "stage": "new"}))
    campaign = CAMPAIGN
    if not campaign:
        listed = step("list campaigns", lambda: c.list_campaigns())
        results = (listed or {}).get("results") or []
        if results:
            campaign = results[0].get("uuid") or results[0].get("id") or ""
            print(f"INFO  using existing campaign {campaign} ({results[0].get('name','')})")
        else:
            created = step("create campaign", lambda: c.create_campaign("Jarvis for Sales - lead to booking"))
            campaign = (created or {}).get("uuid") or (created or {}).get("id") or ""
            print(f"INFO  created campaign {campaign}")
    if campaign:
        step("start campaign", lambda: c.start_campaign(campaign))
        step("push inbound lead", lambda: c.push_inbound_lead(campaign, {
            "phone_number": TEST_PHONE, "name": "Gate Test",
            "message": "I need an online catalog", "language": "en"}))
        step("lead status", lambda: c.lead_status(campaign, search=TEST_PHONE))
    else:
        print("SKIP  campaign calls: no KIPPS_CAMPAIGN_UUID")
    if contact and contact.get("id"):
        step("update contact", lambda: c.update_contact(contact["id"], custom_fields={"stage": "gate-ok"}))
    print("\nWhatsApp send is the Kipps agent's job: the proof is that the pushed lead "
          "starts a workflow and the agent messages the test number.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
