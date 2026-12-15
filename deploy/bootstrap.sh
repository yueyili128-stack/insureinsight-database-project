#!/usr/bin/env bash
# Run as root on the dedicated approved Ubuntu VM. Arguments contain no secrets.
set -euo pipefail
if [ "$#" -ne 3 ]; then echo 'Usage: bootstrap.sh SOURCE_ARCHIVE_URL API_HOST EXPECTED_SHA256'; exit 1; fi
archive_url="$1"
api_host="$2"
expected_sha256="$3"
case "$expected_sha256" in *[!a-f0-9]*|'') echo 'Invalid SHA256'; exit 1;; esac
[ "${#expected_sha256}" -eq 64 ] || exit 1
case "$archive_url" in https://github.com/yueyili128-stack/insureinsight-database-project/*) ;; *) echo 'Unexpected source URL'; exit 1;; esac
case "$api_host" in *[!a-z0-9.-]*|'') echo 'Invalid API host'; exit 1;; esac
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 curl unzip openssl
systemctl enable --now docker
install -d -m 700 /srv/insureinsight-bootstrap
curl --fail --location --retry 3 "$archive_url" -o /srv/insureinsight-bootstrap/source.zip
printf '%s  %s\n' "$expected_sha256" /srv/insureinsight-bootstrap/source.zip | sha256sum --check -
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
