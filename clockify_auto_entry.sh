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

script_output=$(/usr/bin/python3 clockify_auto_entry.py 2>&1)
exit_code=$?
printf "%s\n" "$script_output"

if echo "$script_output" | grep -q "STATUS:ENTRY_CREATED"; then
  msg="Clockify training entry added."
  color="3066993" # green
elif echo "$script_output" | grep -q "STATUS:ENTRY_EXISTS"; then
  msg="Clockify training entry already exists."
  color="16776960" # yellow
else
  msg="Clockify auto entry ran. Status=${exit_code}"
  color="3066993" # green
  if [ $exit_code -ne 0 ]; then
    msg="Clockify auto entry FAILED. Check logs."
    color="15158332" # red
  fi
fi

if [ -z "${DISCORD_WEBHOOK_URL:-}" ]; then
  echo "⚠ DISCORD_WEBHOOK_URL not set; skipping Discord notification."
else
  curl -s -X POST -H 'Content-Type: application/json' \
    -d "{\"embeds\":[{\"title\":\"Clockify Auto Entry\",\"description\":\"${msg}\",\"color\":${color}}]}" \
    "$DISCORD_WEBHOOK_URL" || true
fi

exit $exit_code

