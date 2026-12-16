# Local execution and review

GitHub Pages provides a passwordless browser simulation with exported-model health inference, browser-only quote/policy records, preloaded documents and recorded training evidence. No real backend work occurs there. To use actual PostgreSQL, text analysis and retraining, install Docker and Python 3, clone/download the repository, open its root folder, and run:

```bash
python scripts/configure_docker.py
docker compose -f compose.fullstack.yaml up --build -d
```

Open http://127.0.0.1:8000. Use the privately chosen password with customer, reviewer or admin. The API, PostgreSQL and worker are separate services. No cloud account is needed for Part IV execution.

1. As customer, submit fictional health inputs and create a quote.
2. As reviewer, approve the quote with a reason.
3. As its customer, accept the reviewed quote.
4. As reviewer, issue the accepted policy and inspect Policies.
5. As admin, import public/synthetic text; wait for worker analysis, review the topic and search approved material.
6. Verify at least five distinct current documents across two labels; inspect actual training results, then explicitly promote a passing model or roll back.
7. For persistence evidence, note quote/policy IDs, run `docker compose -f compose.fullstack.yaml down`, restart with `docker compose -f compose.fullstack.yaml up -d`, then sign in again and confirm those IDs remain. Named volumes preserve records; never use `down -v` for normal shutdown.

Readiness: `docker compose -f compose.fullstack.yaml ps`. Logs: `docker compose -f compose.fullstack.yaml logs --tail=100 api worker`. Only public/fictional data is allowed. Do not upload credentials, volumes or private health records.

The current 39-test report and screenshots record earlier actual local PostgreSQL execution. The video is assembled from actual execution screenshots, not a live screen recording or service. Docker startup is supplied for reproducibility; no claim of public backend availability is made. Part II/III Azure artifacts remain historical cloud evidence.

For an automated Docker startup, worker and restart-persistence check, run `python scripts/docker_smoke.py`. See [Windows_Docker_Check.md](Windows_Docker_Check.md). Only a completed run creates `runtime/docker_acceptance.json`; native PostgreSQL checks do not establish Docker readiness.

Owner-run Docker acceptance completed successfully on 2026-12-16; docs/docker_acceptance.json preserves the uploaded result, including successful text training and unchanged contract 21 after container recreation. This evidence is distinct from native PostgreSQL testing.
