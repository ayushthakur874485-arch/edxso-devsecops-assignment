# Operational & Incident Response Runbook
- **Deploy:** `cp .env.example .env && docker compose up --build -d`
- **Rollback:** `git checkout <good-tag> && docker compose up --build -d`
- **CI/CD Gates:** `gitleaks` (secrets), `pip-audit` (dependencies), and `Trivy` (CRITICAL/HIGH CVEs) block release.
- **IR Steps:** Triage -> Contain -> Preserve logs (`docker compose logs api worker > incident_logs.txt`) -> Remediate -> Recover & reconcile credits -> Communicate & postmortem.
