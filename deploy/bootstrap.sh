#!/usr/bin/env bash
# Run as root on the dedicated approved Ubuntu VM. Arguments contain no secrets.
set -euo pipefail
if [ "$#" -ne 2 ]; then echo 'Usage: bootstrap.sh SOURCE_ARCHIVE_URL API_HOST'; exit 1; fi
archive_url="$1"
api_host="$2"
case "$archive_url" in https://github.com/yueyili128-stack/insureinsight-database-project/*) ;; *) echo 'Unexpected source URL'; exit 1;; esac
case "$api_host" in *[!a-z0-9.-]*|'') echo 'Invalid API host'; exit 1;; esac
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 curl unzip openssl
systemctl enable --now docker
install -d -m 700 /srv/insureinsight-bootstrap
curl --fail --location --retry 3 "$archive_url" -o /srv/insureinsight-bootstrap/source.zip
unzip -q -o /srv/insureinsight-bootstrap/source.zip -d /srv/insureinsight-bootstrap
app_dir=/srv/insureinsight-bootstrap/InsureInsight
cd "$app_dir"
if [ ! -f .env ]; then
  umask 077
  db_password=$(openssl rand -hex 24)
  app_password=$(openssl rand -hex 16)
  cat > .env <<VALUES
POSTGRES_PASSWORD=$db_password
DATABASE_URL=postgresql+psycopg://insureinsight:$db_password@database:5432/insureinsight
DEMO_PASSWORD=$app_password
FRONTEND_ORIGINS=https://yueyili128-stack.github.io,https://$api_host
API_HOST=$api_host
VALUES
fi
chmod 600 .env
# Credentials remain only in this root-readable VM file; never echo or commit it.
docker compose -f compose.fullstack.yaml -f deploy/compose.https.yaml up -d --build
printf '%s\n' 'Backend started. Check container health; application credentials are in the private VM .env file.'
