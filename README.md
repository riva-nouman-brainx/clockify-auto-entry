# Clockify Auto Entry Script

Automatically logs 6 hours (12pm-6pm) as "bulk entry" under the "Training" project if the previous day has less than 6 hours logged in Clockify.

## Features

- Checks the previous day's time entries
- Calculates total hours logged
- If less than 6 hours, automatically adds a bulk entry:
  - **Description**: "bulk entry"
  - **Project**: "Training"
  - **Duration**: 6 hours (12:00 PM - 6:00 PM)

## Setup

### 1. Get Your Clockify API Key

1. Go to [Clockify Settings](https://app.clockify.me/user/settings)
2. Scroll down to the "API" section
3. Click "Generate" to create a new API key
4. Copy the key

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file in the project directory:

```bash
CLOCKIFY_API_KEY=your_api_key_here
DISCORD_WEBHOOK_URL=your_discord_webhook_url
# Optional: override project lookup (defaults to Training)
CLOCKIFY_PROJECT_NAME=Training
# Or set a project ID directly to skip lookup
# CLOCKIFY_PROJECT_ID=your_project_id
```

Or export it directly:

```bash
export CLOCKIFY_API_KEY=your_api_key_here
export DISCORD_WEBHOOK_URL=your_discord_webhook_url
export CLOCKIFY_PROJECT_NAME=Training
# export CLOCKIFY_PROJECT_ID=your_project_id
```

### 4. Run the Script

```bash
python clockify_auto_entry.py
```

## Automated Daily Execution

### Using Cron (Linux/macOS)

Add a cron job to run the script daily at 9 AM:

```bash
crontab -e
```

Add this line (adjust paths as needed):

```
0 9 * * * cd /path/to/clockify-auto-entry && /usr/bin/python3 clockify_auto_entry.py >> /var/log/clockify_auto_entry.log 2>&1
```

### Using Task Scheduler (Windows)

1. Open Task Scheduler
2. Create a Basic Task
3. Set trigger to "Daily" at your preferred time
4. Action: Start a program
5. Program: `python`
6. Arguments: `C:\path\to\clockify_auto_entry.py`

### Using launchd (macOS preferred method)

Create a file `~/Library/LaunchAgents/com.clockify.autoentry.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.clockify.autoentry</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/clockify-auto-entry/clockify_auto_entry.py</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>WorkingDirectory</key>
    <string>/path/to/clockify-auto-entry</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>CLOCKIFY_API_KEY</key>
        <string>your_api_key_here</string>
    </dict>
    <key>StandardOutPath</key>
    <string>/tmp/clockify_auto_entry.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/clockify_auto_entry_error.log</string>
</dict>
</plist>
```

Load it with:

```bash
launchctl load ~/Library/LaunchAgents/com.clockify.autoentry.plist
```

## GitHub Actions (runs even if your laptop is off)

1. Push this repo to GitHub.
2. In repository **Settings > Secrets and variables > Actions**, add:
   - `CLOCKIFY_API_KEY`
   - `DISCORD_WEBHOOK_URL`
   - `CLOCKIFY_PROJECT_ID` (recommended) or `CLOCKIFY_PROJECT_NAME`
3. The workflow `.github/workflows/clockify-auto-entry.yml`:
   - Runs daily at `09:00 PKT` (cron is `0 4 * * *`, since Actions uses UTC).
   - Supports manual trigger via “Run workflow”.
   - Sets `RUN_DELAY_MINUTES=0` so it starts immediately.

## Requirements

- Python 3.7+
- A Clockify account with API access
- A project named "Training" in your Clockify workspace

## Notes

- The script uses UTC time for API calls
- Make sure the "Training" project exists in your Clockify workspace
- The script will show available projects if "Training" is not found

