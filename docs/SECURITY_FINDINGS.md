# Application Security, IP Protection & Findings Register

## Findings Register
| ID | Severity | Asset | Impact | Fix | Retest |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SEC-01** | High | `GET /api/jobs/{id}` | Cross-tenant IDOR data leak. | Query scoped by `user_id` + PostgreSQL RLS policy. | **Fixed (404 verified)** |
| **SEC-02** | High | `POST /api/generate` | Double-charging on retries. | `idempotency_key` + atomic `credit_ledger`. | **Fixed (deduplicated)** |
| **SEC-03** | Medium | Dockerfiles | Root container execution. | Non-root `appuser` / `workeruser`. | **Fixed** |
| **SEC-04** | Medium | Auth Header | Demo `X-User-ID` spoofable in prod. | Replace with signed JWT verification at gateway. | Open (Limitation) |
| **SEC-05** | Low | `GET /metrics` | Exposes internal metrics on port 8000. | Restrict to internal monitoring network. | Open (Limitation) |

## Core Evaluation Question
To determine what an AI browser agent or unauthorized user can see, access, and extract:
1. Audit compiled frontend bundles and network traffic to separate public config from secrets.
2. Test every API route for IDOR/BOLA (User B accessing User A's records) and check storage ACLs.
3. Reduce risk by keeping proprietary prompts/logic server-side, enforcing RBAC + database RLS, using short-lived tokens, and adding edge rate limits, bot challenges, and anomaly alerts.
