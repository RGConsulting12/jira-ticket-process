# Security

## What must not be committed

This repository is intended to stay **free of secrets and production data**. Do not commit:

- **API tokens, passwords, private keys** (Jira, GitHub, cloud providers, etc.)
- **`.env` files** or any file containing live credentials (use `.env.example` with placeholders only)
- **Real Jira exports or normalized tickets** that contain employee names, customer data, internal URLs, or issue content from production (`artifacts/`, ad-hoc `exports/`, or any custom directory you use for detect state—add that directory to `.gitignore` if it is not already under `artifacts/`)
- **Service account JSON**, TLS private keys (`.pem`, `.key`), or SSH private keys
- **Machine-specific paths** that reveal internal infrastructure (keep docs generic)

The root **`.gitignore`** excludes common risky paths (`artifacts/`, `.venv/`, `.env`, key material, local `state/`). Review `git status` before every push.

## Safe fixtures

Under `fixtures/`, only **synthetic or clearly fictional** sample JSON should live there. If you replace samples with real data, scrub or regenerate them before committing.

## Reporting a vulnerability

If you believe you have found a security issue in this project, please open a **private** report via [GitHub Security Advisories](https://github.com/RGConsulting12/jira-ticket-process/security/advisories/new) for this repository (or contact the maintainers privately). Do not post exploit details in public issues.

## Disclaimer

This tool processes structured exports you provide locally. You are responsible for **data handling**, retention, and compliance where you run it.
