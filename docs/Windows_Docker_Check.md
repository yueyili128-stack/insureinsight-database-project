# Windows Docker acceptance check

Install Python 3 and Docker Desktop. Open Docker Desktop and wait until its engine is running. Download the full source release from GitHub, extract it, and open PowerShell in the folder containing compose.fullstack.yaml.

Run:

```powershell
python scripts/docker_smoke.py
```

The script prompts privately for credentials, builds and starts the three services, creates a fictional quote and reviewed policy, runs actual document analysis and text-model training, stops and restarts containers without deleting volumes, then checks the same records again. It leaves the application at http://127.0.0.1:8000. It never uses cloud services or promotes a model automatically.

On success, inspect runtime/docker_acceptance.json. This is actual local Docker evidence only after the script completes; the repository does not claim an unobserved pass. Send the PASS result or the error text for review, without sending passwords or .env.

For normal startup: python scripts/configure_docker.py, then docker compose -f compose.fullstack.yaml up --build -d. For normal shutdown: docker compose -f compose.fullstack.yaml down. Never add -v unless deliberately deleting all application data.
