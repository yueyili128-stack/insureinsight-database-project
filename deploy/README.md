# Optional hosting reference

The final submission uses local Docker execution and a GitHub Pages static showcase. Cloud deployment is not an outstanding delivery task. No new paid Part IV resources were created. The scripts in this folder are optional reference material, not executed deployment evidence. Do not execute them without a new hosting decision and a current cost/security review.

For the supported local startup, read ../docs/Local_Startup.md. PostgreSQL is not publicly exposed; the API is loopback-bound. Persist both database and object volumes. Never commit credentials or delete volumes during a normal restart.
