# EDXSO DevSecOps & Product Security Intern — Assignment 1

Production-ready asynchronous AI video generation backend featuring a Redis/RQ background queue, atomic credit ledger, PostgreSQL Row Level Security (RLS), Prometheus/Grafana monitoring and alerting, k6 load testing, and GitHub Actions DevSecOps scanning.

## Project Structure
```text
edxso-devsecops-assignment/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── .github/workflows/security.yml
├── api/                  # Flask API (non-root container, idempotency, /metrics)
├── worker/               # RQ worker (30-90s sim, commit/refund ledger)
├── db/init.sql           # Schema, credit_ledger & PostgreSQL RLS
├── monitoring/           # Prometheus scrape config & alert rules
├── loadtest/k6_test.js   # 50 concurrent VUs load test
├── docs/                 # Postmortem, Security Findings, Runbook & Architecture
└── screenshots/          # Live dashboard, firing alert & test evidence
Quick Start
PowerShell
Copy-Item .env.example .env
docker compose up --build -d
API: http://localhost:8000 (/health, /metrics, /api/generate, /api/jobs/{id})

Prometheus (Alerts & Targets): http://localhost:9090

Grafana Dashboard: http://localhost:3000 (default login: admin / admin)

Documentation
System & Security Architecture Diagrams

Task 5: Blameless Incident Postmortem

Task 6: Security Findings Register & IP Protection

Task 7: Operational & Incident Response Runbook

Known Limitations
Demo authentication uses the X-User-ID header for local testing; production deployments should replace this with signed JWT verification at the API gateway.

/metrics is exposed on port 8000 for local Prometheus scraping and should be isolated to an internal network in production.

AI Tool Disclosure
AI assistance (Gemini) was used to scaffold boilerplate configuration files (docker-compose.yml, Flask/RQ starter code, Prometheus alert rules, GitHub Actions workflow, and documentation templates). All services, API flows, idempotency/IDOR isolation checks, Prometheus alerts, and Grafana dashboards were executed, verified, and captured locally on Docker Desktop.
