import os, sys, tempfile, unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.flow import SalesFlow, IST
from src.store import Store
from tests.fake_kipps import FakeKipps


def make_flow(push=True):
    tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False)
    tmp.close()
    os.unlink(tmp.name)
    return SalesFlow(FakeKipps(), Store(tmp.name), campaign_uuid="11111111-1111-1111-1111-111111111111", push_to_campaign=push)


class FlowTests(unittest.TestCase):
    def test_happy_path_books_a_slot(self):
        flow = make_flow()
        r1 = flow.inbound("+919000000001", "Ravi", "I need an online catalog", language="en")
        self.assertTrue(r1["saved"])
        self.assertIn("catalog", r1["reply"].lower())
        flow.answer("+919000000001", "catalog")
        flow.answer("+919000000001", "25k")
        r4 = flow.answer("+919000000001", "now")
        self.assertEqual(r4["stage"], "offer")
        self.assertEqual(r4["decision"]["outcome"], "book")
        r5 = flow.answer("+919000000001", "1")
        self.assertEqual(r5["stage"], "booked")
        lead = flow.store.get_lead("+919000000001")
        self.assertIsNotNone(flow.store.data["bookings"].get("+919000000001"))
        kinds = {t["kind"] for t in flow.store.data["tasks"]}
        self.assertIn("reminder", kinds)
        self.assertIn("no_reply_followup", kinds)
        # the save step wrote to Kipps with tags and custom fields
        created = [c for c in flow.client.calls if c[0] == "create_contact"]
        self.assertEqual(len(created), 1)
        self.assertIn("whatsapp-lead", created[0][2])

    def test_new_lead_is_pushed_into_the_campaign(self):
        flow = make_flow()
        flow.inbound("+919000000007", "Iqbal", "catalog chahiye", language="hi")
        pushed = [c for c in flow.client.calls if c[0] == "push_inbound_lead"]
        self.assertEqual(len(pushed), 1)
        self.assertEqual(pushed[0][2]["phone_number"], "+919000000007")

    def test_push_can_be_switched_off(self):
        flow = make_flow(push=False)
        flow.inbound("+919000000008", "Zoya", "hi")
        self.assertEqual([c for c in flow.client.calls if c[0] == "push_inbound_lead"], [])

    def test_human_request_escalates(self):
        flow = make_flow()
        flow.inbound("+919000000002", "Meera", "hi", language="en")
        r = flow.answer("+919000000002", "I want to talk to a person")
        self.assertEqual(r["stage"], "escalated")
        self.assertEqual(len(flow.store.data["escalations"]), 1)

    def test_out_of_scope_escalates(self):
        flow = make_flow()
        flow.inbound("+919000000003", "Sam", "hello", language="en")
        flow.answer("+919000000003", "I need a mobile game")
        flow.answer("+919000000003", "25k")
        r = flow.answer("+919000000003", "now")
        self.assertEqual(r["stage"], "escalated")

    def test_small_budget_nurtures(self):
        flow = make_flow()
        flow.inbound("+919000000004", "Asha", "hi", language="en")
        flow.answer("+919000000004", "catalog")
        flow.answer("+919000000004", "under 10k")
        r = flow.answer("+919000000004", "now")
        self.assertEqual(r["stage"], "nurture")
        self.assertTrue(any(t["kind"] == "nurture_followup" for t in flow.store.data["tasks"]))

    def test_hindi_reply_uses_hindi_template(self):
        flow = make_flow()
        r = flow.inbound("+919000000005", "Rahul", "catalog chahiye", language="hi")
        self.assertIn("Namaste", r["reply"])

    def test_tick_sends_reminder_when_due(self):
        flow = make_flow()
        flow.inbound("+919000000006", "Nita", "hi", language="en")
        flow.answer("+919000000006", "catalog")
        flow.answer("+919000000006", "25k")
        flow.answer("+919000000006", "now")
        flow.answer("+919000000006", "1")
        future = (datetime.now(IST) + timedelta(days=5)).isoformat(timespec="seconds")
        sent = flow.tick(now=future)
        self.assertGreaterEqual(len(sent), 2)
        bodies = " ".join(s["body"] for s in sent).lower()
        self.assertTrue("reminder" in bodies or "checking in" in bodies)


if __name__ == "__main__":
    unittest.main(verbosity=2)
