# Deployment layout

The frontend in web/ is static and suitable for GitHub Pages. It calls the approved HTTPS API origin from web/config.json. The Python API reuses existing services and the same 52-table PostgreSQL schema. A separate worker uses the same database and persisted lake/model volume. The original Streamlit interface remains available locally.

## Local verification

Install requirements.txt and requirements-api.txt, then run python scripts/run_api.py. Choose a private password. Open http://127.0.0.1:8000. Login accounts are customer, customer2, reviewer and admin. The local launcher starts a native PostgreSQL server and worker; Windows can use Docker or an external secured database. The API service is single-process: sessions expire after one hour and restart invalidates them. There is no browser role-switch authorization.

## Dedicated Azure VM

Only deploy within the approved budget and resource group after checking current Portal prices. Proposed size is Standard_B2s (2 vCPU, 4GB) or an explicitly reviewed comparable size. The VM hosts PostgreSQL, API and worker containers. PostgreSQL has no published host port; API is loopback-bound on port 8000. Caddy publishes only ports 80/443 for HTTPS and certificate validation. Do not publish port 5432. SSH ingress is not required for Portal Run Command.

Use compose.fullstack.yaml with deploy/compose.https.yaml. bootstrap.sh downloads the specific public submission archive and generates application/database passwords in a root-readable .env file on the VM. Never include that .env, runtime volumes, private keys or login tokens in Git. Retrieve the application password privately through authorized VM administration and deliver it separately to intended reviewers; do not put it into GitHub Pages. The deployment does not create an identity provider or production healthcare security boundary.

Set API_HOST to the VM's Azure DNS hostname. Set web/config.json apiBase to https://API_HOST, without /api. Allow only the frontend origin in FRONTEND_ORIGINS. HTTPS request routing and preflight must be verified after deployment. CORS is not authentication: all protected API operations require an expiring bearer session and active database account.

## Seven-day cost control

Record the actual deployment time, quoted hourly compute/disk/IP rates and a shutdown time no later than seven days after creation. Azure DevTestLab ComputeVmShutdownTask supports weekly recurrence and can deallocate the VM at the chosen next-week time without granting the application cloud-management permissions. Verify that its first occurrence is after deployment and before the approved expiry; do not accidentally schedule shutdown the same day. Azure stopped/deallocated state and remaining disk/IP charges must be checked. The operation budget is not a billing hard cap.

## Persisted data and release checks

Back up PostgreSQL plus lake-data consistently. Replace application code without deleting volumes. Before publishing a release, verify health, authenticated quote creation, review/accept/issue, download ownership checks, document analysis and review, retrieval and actual training/promotion. Deleting volumes is destructive and is not part of normal deployment or update.

The repository may contain an earlier static preview. The API-backed frontend must not silently fall back to browser-local records or substitute recorded training output when the backend is offline. Report an unavailable backend clearly. A GitHub Pages URL or planned API hostname is not evidence that the backend is deployed.

## Verified release status, December 15, 2026

GitHub Pages publication succeeded. The local API integration suite passed 38 tests against actual PostgreSQL. Existing B2s location restrictions prevented the original VM choice, and Azure rejected the West US 2 Standard Basv2 Family request for two vCPUs. No new paid deployment resources were created, no online API hostname is claimed, and no seven-day shutdown schedule is claimed to exist. Resolve compute quota or approve another hosting plan before running the deployment. The archive bootstrap requires its immutable source URL, approved API hostname and expected SHA256 digest.
