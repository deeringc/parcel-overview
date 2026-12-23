# parcel-overview

A Mistral Studio agent that reads the user's Gmail inbox and produces a complete overview of all
incoming packages across vendors and carriers: status, tracking numbers, delivery mode (home / pickup
point / locker / shop), locations, expected delivery dates, pickup deadlines, and pickup codes / QR
codes. Delivery threads are tagged with a `Parcels` label in Gmail.

- Agent definition: `main.py` (Agents SDK, `gmail` connector)
- Deploy: `mistral agents deploy` (builds the pushed commit of this repository)
- Chat: `mistral agents chat parcel-overview`
- A scheduled Mistral Workflow (see the `digest/` module) runs the agent daily and emails the overview.
