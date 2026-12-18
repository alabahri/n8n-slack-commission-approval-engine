# Two-Way Interactive Slack Approval Engine (Sales Commissions)

[![CI](https://github.com/alabahri/n8n-slack-commission-approval-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/alabahri/n8n-slack-commission-approval-engine/actions/workflows/ci.yml)
![n8n](https://img.shields.io/badge/n8n-2_Workflows-EA4B71?style=flat-square&logo=n8n&logoColor=white)
![Slack Interactive](https://img.shields.io/badge/Slack-One_Click_Approval-4A154B?style=flat-square&logo=slack&logoColor=white)
![HubSpot CRM](https://img.shields.io/badge/HubSpot-Idempotency_Lock-FF7A59?style=flat-square&logo=hubspot&logoColor=white)
![Nodes](https://img.shields.io/badge/Total_Nodes-29-10B981?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-1E293B?style=flat-square)

A **29-node, two-workflow human-in-the-loop commission engine** that audits every qualified sales meeting against **6-month company history**, dispatches one-click **Approve / Reject** interactive Slack cards, handles signed idempotent webhook decisions in `<10 seconds`, and emails final payout decisions back to sales reps.

---

## The Business Problem

Paying per-meeting sales commissions manually creates friction and financial leakage:
- Managers struggle to verify across CRM records whether another rep already booked the same company within the past 6 months (causing **duplicate commission payouts**).
- Approving/rejecting commissions over messy Slack threads leaves CRM properties out of sync and sparks payroll disputes.
- Clicking an approval link twice in Slack can overwrite audit history unless the webhook enforces server-side idempotency.

---

## Operational Capacity & Impact Model

> *Note: Impact figures reflect the deterministic audit checks, hourly SLA windows, and idempotency guards implemented directly in the two workflows.*

| Safeguard / Metric | Workflow Implementation | Business Impact |
|---|---|---|
| **Duplicate Payout Prevention** | Queries HubSpot for prior meetings linked to the same **Associated Company over the last 6 months** | **0 duplicate commissions** paid on repeat accounts |
| **Hourly SLA Sweep** | Runs every hour `09:00–20:00` Mon–Fri (`0 9-20 * * 1-5`) with a **72h + timezone buffer** | Catches every qualified meeting automatically without batch delays |
| **1-Click Manager Approval** | Interactive Slack card with signed Approve / Reject action links + HTML rejection reason picker | **< 10 sec decision turnaround** (replaces multi-email back-and-forth) |
| **Double-Click Idempotency** | Reads HubSpot `propertiesWithHistory` before updating; returns a read-only audit timestamp page if already decided | **100% immutable decision integrity** |
| **Signed Webhook Auth** | Validates shared secret query token + numeric deal ID before any CRM write; returns `403` on tampered links | Prevents unauthorized commission approvals |

---

## Visual Architecture

### Two-Way Audit & Decision Flow

```mermaid
flowchart LR
  subgraph WF1[01 · Hourly Commission Audit & Notify]
    A[Hourly Cron M-F 9h-20h] --> B[Fetch Unreviewed Deals]
    B --> C[Lookup Company + 6-Month Meeting History]
    C --> D[Evaluate Eligibility Rules]
    D --> E[Write Status + Post Signed Slack Card]
    A --> F[Fetch Decided Unnotified Deals]
    F --> G[Render & Email Final Outcome to Rep]
  end

  subgraph WF2[02 · Interactive Slack Decision Webhook]
    W[Slack Click Webhook] --> V{Valid Secret Token?}
    V -- No --> R403[403 Forbidden HTML]
    V -- Yes --> H[Read HubSpot Property History]
    H --> I{Already Decided?}
    I -- Yes --> Lock[Render Timestamped Audit Page]
    I -- No --> P{Reject Needs Reason?}
    P -- Yes --> Form[HTML Reason Picker]
    P -- No --> Save[Commit Status & Render Confirmation]
  end
```

---

## Repository Contents

| File | Trigger | Nodes | Role |
|---|---|---|---|
| [`01-hourly-commission-audit-and-notify.json`](workflows/01-hourly-commission-audit-and-notify.json) | `0 9-20 * * 1-5` | 16 | Parallel Track A (audits unreviewed meeting deals against 6-month company history & source rules, posts interactive Slack cards) + Track B (emails reps after approval/rejection). |
| [`02-interactive-slack-decision-webhook.json`](workflows/02-interactive-slack-decision-webhook.json) | `GET /commission-decision` | 13 | Signed webhook endpoint rendering interactive confirmation HTML, rejection-reason forms, and immutable history-locked pages. |

---

## Setup & Configuration

1. Import both JSON workflows from [`workflows/`](workflows/) into n8n and publish Workflow 02 so its `/commission-decision` webhook URL is active.
2. Attach **HubSpot App Token**, **Slack Bot Token**, and **SMTP/Email** credentials.
3. Replace placeholders in both workflows (see [`.env.example`](.env.example)): `YOUR_N8N_INSTANCE_URL`, `YOUR_WEBHOOK_APPROVAL_SECRET`, `YOUR_HUBSPOT_PORTAL_ID`, `YOUR_SLACK_ADMIN_CHANNEL_ID`, and rep HubSpot owner IDs.

---

## Author & License

Built by **Ala Bahri** · [GitHub](https://github.com/alabahri) · Released under the [MIT License](LICENSE).
