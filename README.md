# Jarvis for Sales — WhatsApp lead-to-booking on Kipps.AI

A WhatsApp agent that takes a lead from first message to a booked call without a human
in the loop, and knows when to hand over. Built for the Kipps.AI Agentic AI Hackathon,
Season 2, Sales track.

Status: the workflow, the Kipps API client, the message templates and the tests are built
and passing. The live run against a real Kipps account and WhatsApp number is the next
step; nothing here is presented as live until it is.

## The three automated steps

1. **SAVE.** An inbound WhatsApp lead is written to Kipps Contacts with tags and custom
   fields (service, budget band, timeline, language, source), so the record exists before
   the conversation goes further.
2. **ACTION.** The agent asks three questions, applies a fixed decision rule, and then
   either offers three real slots and books one, nurtures a lead that is not ready, or
   escalates. The rule is deterministic: same answers, same outcome, every time.
3. **FOLLOW-UP.** A confirmation with the slot, a reminder a day before (clamped so it is
   never in the past), one nudge if the lead goes quiet for 24 hours, and a nurture
   follow-up at 72 hours.

**Escalation.** A lead who asks for a person, or asks for something outside what the
studio builds, is handed to a human with the whole transcript attached.

## Dual channel

Kipps Contacts is the system of record (the SAVE step). The WhatsApp agent inside a Kipps
campaign is what talks to the lead. This repo holds the glue: the qualification rule, the
booking, the follow-up schedule and the escalation, plus a small webhook receiver that
Kipps can call.

## Layout

```
src/flow.py            SAVE, ACTION, FOLLOW-UP, escalation
src/qualify.py         the decision rule, pure functions
src/booking.py         slot offering and booking records
src/messages.py        English and Hindi templates, same facts in both
src/kipps_client.py    Kipps API client (contacts, campaign start, inbound webhook, leads)
src/webhook_server.py  inbound receiver for the Kipps workflow node
src/store.py           JSON store for leads, messages, bookings, tasks
tests/                 six tests, run with: python3 -m unittest discover -s tests -t .
mock/demo.py           three-lead dry run against an in-memory stand-in, no keys needed
```

## Running the dry run

```
python3 mock/demo.py
```

It prints a full transcript for three leads: one books a call, one asks for a human and is
escalated with context, one is a Hindi lead with a small budget and is nurtured.

## Running against Kipps

```
cp .env.example .env      # then fill it in
export $(grep -v '^#' .env | xargs)
python3 -m src.webhook_server
```

The four calls that matter: create a contact, start the campaign, send one WhatsApp
message through the agent, receive one inbound webhook.

## Honest limits

- The decision rule is deliberately simple and readable; it is not a model call.
- The store is a JSON file, good for a demo, not for production.
- Slot booking writes to the contact and to the store; calendar sync is not wired yet.
- No message is sent outside the Kipps agent, and no number is messaged without consent.

## The live Kipps.AI workflow

The campaign in the Kipps account carries the same three steps as nodes on the canvas:

```
API / Webhook trigger  ->  WhatsApp Template (qualification-questions)
                       ->  Lead Qualification (qualify-inbound-lead)
                       ->  WhatsApp Template (booking-follow-up)
```

![Workflow canvas](docs/workflow-canvas.png)

- **Trigger.** `https://backend.kipps.ai/campaign/webhook/<campaign-uuid>/dndnode_1/inbound/`
  with an `Authorization: Api-Key <key>` header. Without the header the endpoint answers
  `401 Authentication credentials were not provided`. The header that works is `Authorization: Api-Key <key>`; a bare `Api-Key:` header is not accepted.
- **Qualification node.** Prompt written in the node: HOT is a real problem, a timeline and
  a pricing or demo question; WARM is a problem with no timeline or budget; COLD is not
  interested, wrong person or unrelated; UNKNOWN is no reply or too little to judge. It
  extracts `timeline`, `budget` and `company` and saves the status and score on the lead.
- **Follow-up node.** The second template carries the booking message.
- **Account-level limits found the hard way.** Campaigns only start between 09:00 and
  20:00 IST. WhatsApp messages are paid from the organization credit balance. A WhatsApp
  number has to be connected through Meta onboarding before a template node can send.

## What is verified and what is not

| Item | State |
| --- | --- |
| Contact create / update through the API | Verified, 201 and 200 |
| Campaign create | Verified, 201 |
| Workflow saved on the canvas | Verified, the campaign page reports it saved |
| Trigger endpoint exists and needs the API key | Verified, 401 without the header |
| Trigger accepts a live lead | Verified 15 Dec 2026: `POST` with `Authorization: Api-Key <key>` returned `200 {"status":"accepted","contact_id":"77e59a2f-...","campaign_id":"1798ca90-..."}`; the contact appeared in Contacts as source `Inbound Webhook` and the campaign participant count went 0 to 1 |
| Campaign start | Blocked 15 Dec 2026: `400 Workflow is not ready to start` - both WhatsApp nodes still need a template and a sending number |
| WhatsApp template send | Pending: the WhatsApp number needs Meta onboarding, which needs a payment method on the Integration page |

