"""End-to-end dry run with the in-memory Kipps stand-in. No keys, no network."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.flow import SalesFlow
from src.store import Store
from tests.fake_kipps import FakeKipps

path = os.path.join(tempfile.gettempdir(), "kipps-demo-store.json")
if os.path.exists(path):
    os.unlink(path)
client = FakeKipps()
flow = SalesFlow(client, Store(path), campaign_uuid="demo-campaign")

def show(label, res):
    print(f"\n--- {label}")
    print("lead :", res.get("reply"))
    print("stage:", res.get("stage"), "| decision:", (res.get("decision") or {}).get("outcome", "-"))

print("=== Lead A: a real fit, books a call")
flow.inbound("+919000000101", "Ravi", "Hi, I saw your site. I need an online catalog for my showroom.", language="en")
print("\nlead :", flow.store.messages_for("+919000000101")[-1]["body"])
show("A answers service", flow.answer("+919000000101", "catalog"))
show("A answers budget", flow.answer("+919000000101", "25k to 50k"))
show("A answers timeline", flow.answer("+919000000101", "now"))
show("A picks a slot", flow.answer("+919000000101", "1"))

print("\n=== Lead B: asks for a person, escalates with context")
flow.inbound("+919000000102", "Meera", "hello", language="en")
print("\nlead :", flow.store.messages_for("+919000000102")[-1]["body"])
show("B asks for a human", flow.answer("+919000000102", "mujhe insaan se baat karni hai"))

print("\n=== Lead C: Hindi lead, small budget, nurtured")
flow.inbound("+919000000103", "Asha", "catalog chahiye", language="hi")
print("\nlead :", flow.store.messages_for("+919000000103")[-1]["body"])
flow.answer("+919000000103", "catalog")
flow.answer("+919000000103", "under 10k")
show("C timeline", flow.answer("+919000000103", "is mahine"))

print("\n=== What was written to Kipps (SAVE step)")
for call in client.calls:
    print(" ", call[0], call[1] if len(call) > 1 else "")

print("\n=== Scheduled follow-ups")
for t in flow.store.data["tasks"]:
    print(" ", t["kind"], "due", t["due_at"], t["payload"])

print("\n=== Escalations")
for e in flow.store.data["escalations"]:
    print(" ", e["phone"], "|", e["reason"], "|", len(e["transcript"]), "messages of context")
