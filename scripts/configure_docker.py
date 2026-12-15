"""Configure the local Docker demo with private credentials; Python 3 standard library only."""
from pathlib import Path
import getpass,secrets
from urllib.parse import quote
root=Path(__file__).resolve().parents[1]
path=root/'.env'
if path.exists():
 raise SystemExit('Existing .env retained. Edit it privately if configuration changes are needed.')
password=getpass.getpass('Choose application password (12+ characters): ')
if len(password)<12 or any(c in password for c in "\r\n'\\"):
 raise SystemExit("Use 12+ characters without newlines, backslashes or single quotes.")
if password!=getpass.getpass('Confirm application password: '):
 raise SystemExit('Passwords do not match; no file created.')
db=secrets.token_hex(24)
with path.open('x',encoding='utf-8') as f:
 f.write(f"POSTGRES_PASSWORD={db}\nDATABASE_URL=postgresql+psycopg://insureinsight:{quote(db,safe='')}@database:5432/insureinsight\nDEMO_PASSWORD='{password}'\nFRONTEND_ORIGINS=http://127.0.0.1:8000,http://localhost:8000\n")
path.chmod(0o600)
print('Private .env created. Run docker compose -f compose.fullstack.yaml up --build -d')
