# Incident Postmortem: Production Video Generation Outage (Friday 10:05 IST)

**Date:** Friday (Fictional Incident Scenario)
**Duration:** 4 hours 5 minutes (10:05 IST - 14:10 IST)
**Severity:** SEV-1
**Status:** Resolved (Credits pending reconciliation)

## 1. Executive Summary
A manual frontend deployment at 10:05 IST introduced a hardcoded local API endpoint (`http://localhost:8000/api`) into production. For 4 hours and 5 minutes, every "Generate Video" request failed while user credits were still deducted. The outage was surfaced via a customer WhatsApp complaint at 12:40 IST. **312 generation attempts failed** with unrefunded credit deductions.

## 2. Timeline (IST)
| Time | Event |
| :--- | :--- |
| **10:05** | New frontend version deployed manually on Friday morning. |
| **10:20** | Sign-ups continue; every Generate Video click fails. Credits still deducted. |
| **12:40** | First customer complaint arrives by WhatsApp (2h 20m detection gap). |
| **13:30** | Developer finds production frontend is calling `http://localhost:8000/api`. |
| **14:10** | Old version restored manually. 312 generations failed; credits unrefunded. |

## 3. Root Cause & Detection Gap
- **Root Cause:** Manual frontend deployment without CI/CD environment validation allowed `http://localhost:8000/api` into production.
- **Detection Gap:** No synthetic checks or zero-traffic alerts existed. The `VideoGenerationStopped` Prometheus alert (`rate(video_jobs_created_total[5m]) == 0`) detects this failure within **5 minutes**.

## 4. Credit Reconciliation & Refund Plan (312 Failed Jobs)
1. Identify affected rows in `jobs` with `status = 'FAILED'` in the incident window that have no `REFUND` entry in `credit_ledger`.
2. Insert `REFUND` entries inside a single transaction using `ON CONFLICT (job_id, entry_type) DO NOTHING` and increment `users.credit_balance` only for newly inserted rows.
3. Verify total refunded count equals 312 and notify affected users.

## 5. Corrective Actions
| ID | Action Item | Priority | Owner |
| :--- | :--- | :--- | :--- |
| **CA-1** | Block manual prod deploys; enforce CI/CD check rejecting `localhost` in prod builds. | P0 | DevOps Lead |
| **CA-2** | Enforce atomic reserve-commit-refund credit ledger. | P0 | Backend Lead |
| **CA-3** | Deploy `VideoGenerationStopped` alert routed to PagerDuty/Slack. | P1 | SRE / On-Call |
| **CA-4** | Add post-deploy synthetic smoke test blocking rollout on failure. | P1 | QA / DevOps |
| **CA-5** | Freeze non-emergency Friday deployments. | P2 | Engineering Manager |
| **CA-6** | Run idempotent refund script for all 312 failed jobs. | P0 | Billing / Backend |
