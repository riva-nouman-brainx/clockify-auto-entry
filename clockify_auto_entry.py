#!/usr/bin/env python3
"""
Clockify Auto Entry Script
Automatically logs 6 hours (12pm-6pm) as "bulk entry" under "Training" project
if the previous day has less than 6 hours logged.
"""

import os
import requests
import time
from datetime import datetime, timedelta
from typing import Optional

# Attempt to load .env if python-dotenv is available; otherwise skip.
try:  # pragma: no cover - optional dependency
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

if load_dotenv:
    load_dotenv()

# Configuration
API_KEY = os.getenv("CLOCKIFY_API_KEY")
BASE_URL = "https://api.clockify.me/api/v1"
MINIMUM_HOURS = 6
BULK_ENTRY_DESCRIPTION = "bulk entry"
TRAINING_PROJECT_NAME = os.getenv("CLOCKIFY_PROJECT_NAME", "Training")
TRAINING_PROJECT_ID = os.getenv("CLOCKIFY_PROJECT_ID")
# For testing we schedule the run a few minutes from now.
# Adjust or override via RUN_DELAY_MINUTES env var as needed.
RUN_DELAY_MINUTES = int(os.getenv("RUN_DELAY_MINUTES", "2"))


class ClockifyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "X-Api-Key": api_key,
            "Content-Type": "application/json"
        }
        self.user_id: Optional[str] = None
        self.workspace_id: Optional[str] = None
        self.training_project_id: Optional[str] = None

    def get_user_info(self) -> dict:
        """Get current user information including user ID and default workspace."""
        response = requests.get(f"{BASE_URL}/user", headers=self.headers)
        response.raise_for_status()
        user_data = response.json()
        self.user_id = user_data["id"]
        self.workspace_id = user_data["defaultWorkspace"]
        print(f"✓ User: {user_data['name']} (ID: {self.user_id})")
        print(f"✓ Workspace ID: {self.workspace_id}")
        return user_data

    def get_projects(self) -> list:
        """Get all projects in the workspace (paged)."""
        projects = []
        page = 1
        page_size = 200  # API max is 1000; 200 is plenty here.
        while True:
            response = requests.get(
                f"{BASE_URL}/workspaces/{self.workspace_id}/projects",
                headers=self.headers,
                params={
                    "page": page,
                    "page-size": page_size,
                    "archived": "false"
                }
            )
            response.raise_for_status()
            batch = response.json()
            projects.extend(batch)
            if len(batch) < page_size:
                break
            page += 1
        return projects

    def find_training_project(self) -> Optional[str]:
        """Find the Training project ID."""
        if TRAINING_PROJECT_ID:
            self.training_project_id = TRAINING_PROJECT_ID
            print(f"✓ Using configured project ID: {self.training_project_id}")
            return self.training_project_id

        projects = self.get_projects()
        for project in projects:
            if project["name"].lower() == TRAINING_PROJECT_NAME.lower():
                self.training_project_id = project["id"]
                print(f"✓ Found '{TRAINING_PROJECT_NAME}' project (ID: {self.training_project_id})")
                return self.training_project_id
        
        print(f"✗ Project '{TRAINING_PROJECT_NAME}' not found!")
        print("Available projects:")
        for project in projects:
            print(f"  - {project['name']} (ID: {project['id']})")
        return None

    def get_time_entries_for_date(self, date: datetime) -> list:
        """Get all time entries for a specific date."""
        # Set start and end of the day in ISO format
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = date.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        params = {
            "start": start_of_day.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end": end_of_day.strftime("%Y-%m-%dT%H:%M:%SZ")
        }
        
        response = requests.get(
            f"{BASE_URL}/workspaces/{self.workspace_id}/user/{self.user_id}/time-entries",
            headers=self.headers,
            params=params
        )
        response.raise_for_status()
        return response.json()

    def calculate_total_hours(self, entries: list) -> float:
        """Calculate total hours from time entries."""
        total_seconds = 0
        for entry in entries:
            if entry.get("timeInterval") and entry["timeInterval"].get("duration"):
                duration = entry["timeInterval"]["duration"]
                # Parse ISO 8601 duration (e.g., "PT1H30M" or "PT3600S")
                total_seconds += self._parse_duration(duration)
            elif entry.get("timeInterval"):
                # Calculate from start and end if duration not available
                start = entry["timeInterval"].get("start")
                end = entry["timeInterval"].get("end")
                if start and end:
                    start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
                    end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
                    total_seconds += (end_dt - start_dt).total_seconds()
        
        return total_seconds / 3600  # Convert to hours

    def _parse_duration(self, duration: str) -> int:
        """Parse ISO 8601 duration string to seconds."""
        if not duration or not duration.startswith("PT"):
            return 0
        
        duration = duration[2:]  # Remove "PT"
        seconds = 0
        current_num = ""
        
        for char in duration:
            if char.isdigit():
                current_num += char
            elif char == "H":
                seconds += int(current_num) * 3600
                current_num = ""
            elif char == "M":
                seconds += int(current_num) * 60
                current_num = ""
            elif char == "S":
                seconds += int(current_num)
                current_num = ""
        
        return seconds

    def create_time_entry(self, date: datetime, description: str, project_id: str, 
                          start_hour: int = 12, end_hour: int = 18) -> dict:
        """Create a new time entry."""
        start_time = date.replace(hour=start_hour, minute=0, second=0, microsecond=0)
        end_time = date.replace(hour=end_hour, minute=0, second=0, microsecond=0)
        
        payload = {
            "start": start_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end": end_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "description": description,
            "projectId": project_id,
            "billable": False
        }
        
        response = requests.post(
            f"{BASE_URL}/workspaces/{self.workspace_id}/time-entries",
            headers=self.headers,
            json=payload
        )
        response.raise_for_status()
        return response.json()


def main():
    """Main function to check and auto-log time entries."""
    print("=" * 60)
    print("Clockify Auto Entry Script")
    print("=" * 60)

    if RUN_DELAY_MINUTES > 0:
        scheduled_time = datetime.utcnow() + timedelta(minutes=RUN_DELAY_MINUTES)
        print(f"⏱ Scheduled run in {RUN_DELAY_MINUTES} minute(s) at "
              f"{scheduled_time.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        while True:
            remaining = (scheduled_time - datetime.utcnow()).total_seconds()
            if remaining <= 0:
                break
            # Sleep in short intervals to allow a responsive countdown.
            time.sleep(min(remaining, 15))
        print("▶ Starting Clockify check...")
    
    # Validate API key
    if not API_KEY:
        print("✗ Error: CLOCKIFY_API_KEY environment variable not set!")
        print("  Please create a .env file with your API key or set the environment variable.")
        return
    
    # Initialize client
    client = ClockifyClient(API_KEY)
    status = "unknown"  # entry_created | entry_exists | error
    
    try:
        # Get user info
        print("\n📡 Connecting to Clockify...")
        client.get_user_info()
        
        # Find Training project
        print("\n🔍 Looking for Training project...")
        if not client.find_training_project():
            print("\n✗ Cannot proceed without Training project!")
            return
        
        # Calculate target day (today, UTC)
        target_day = datetime.utcnow()
        target_day_str = target_day.strftime("%B %d, %Y")
        
        print(f"\n📅 Checking entries for: {target_day_str}")
        
        # Get time entries for today
        entries = client.get_time_entries_for_date(target_day)
        total_hours = client.calculate_total_hours(entries)
        
        print(f"   Found {len(entries)} entries")
        print(f"   Total hours logged: {total_hours:.2f} hours")
        
        # Check if we need to add bulk entry
        if total_hours >= MINIMUM_HOURS:
            print(f"\n✓ Already logged {total_hours:.2f} hours (>= {MINIMUM_HOURS} hours)")
            print("  No action needed!")
            status = "entry_exists"
        else:
            print(f"\n⚠ Only {total_hours:.2f} hours logged (< {MINIMUM_HOURS} hours)")
            print(f"  Adding bulk entry for {MINIMUM_HOURS} hours (12:00 PM - 6:00 PM)...")
            
            # Create bulk entry
            entry = client.create_time_entry(
                date=target_day,
                description=BULK_ENTRY_DESCRIPTION,
                project_id=client.training_project_id,
                start_hour=12,
                end_hour=18
            )
            
            print(f"\n✓ Successfully created bulk entry!")
            print(f"  Entry ID: {entry.get('id')}")
            print(f"  Description: {BULK_ENTRY_DESCRIPTION}")
            print(f"  Project: {TRAINING_PROJECT_NAME}")
            print(f"  Duration: 6 hours (12:00 PM - 6:00 PM)")
            status = "entry_created"
        
        print("\n" + "=" * 60)
        print("Script completed successfully!")
        print("=" * 60)
        if status == "unknown":
            status = "entry_exists"
        print(f"STATUS:{status.upper()}")
        
    except requests.exceptions.HTTPError as e:
        print(f"\n✗ API Error: {e}")
        if e.response is not None:
            print(f"  Response: {e.response.text}")
        status = "error"
        print(f"STATUS:{status.upper()}")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        status = "error"
        print(f"STATUS:{status.upper()}")


if __name__ == "__main__":
    main()

