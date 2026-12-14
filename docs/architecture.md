# Architecture

```
Lead on WhatsApp
      |
      v
Kipps WhatsApp agent (campaign)  <--- qualification prompt, slots
      |                                   ^
      | inbound message                   | outbound reply
      v                                   |
src/webhook_server.py  --->  src/flow.py  --->  src/qualify.py (decision rule)
                                  |                |
                                  |                +--> src/booking.py (slots)
                                  v
                        src/kipps_client.py  --->  Kipps API
                                  |                 - POST /api/v1/contacts/contacts/      (SAVE)
                                  |                 - PATCH /api/v1/contacts/contacts/{id}/ (stage, slot)
                                  |                 - POST /campaign/campaigns/{uuid}/start/
                                  |                 - POST /campaign/webhook/{uuid}/inbound/
                                  v
                            src/store.py (leads, messages, bookings, tasks)
                                  |
                                  v
                        follow-up scheduler (reminder, nudge, nurture, escalation)
```

Two channels, one record: the conversation lives in WhatsApp, the lead lives in Kipps
Contacts, and this service holds the decisions in between.
