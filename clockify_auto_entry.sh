#!/bin/zsh
# Wrapper to run the Clockify auto-entry script and send a Discord notification.
set -euo pipefail

cd /Users/brainxtechnologies/Documents/company-projects/clockify-auto-entry

# Load .env if present (helps when python-dotenv is not installed)
if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

/usr/bin/python3 clockify_auto_entry.py
exit_code=$?

msg="Clockify auto entry ran. Status=${exit_code}"
color="3066993" # green
if [ $exit_code -ne 0 ]; then
  msg="Clockify auto entry FAILED. Check logs."
  color="15158332" # red
fi

if [ -z "${DISCORD_WEBHOOK_URL:-}" ]; then
  echo "⚠ DISCORD_WEBHOOK_URL not set; skipping Discord notification."
else
  curl -s -X POST -H 'Content-Type: application/json' \
    -d "{\"embeds\":[{\"title\":\"Clockify Auto Entry\",\"description\":\"${msg}\",\"color\":${color}}]}" \
    "$DISCORD_WEBHOOK_URL" || true
fi

exit $exit_code

