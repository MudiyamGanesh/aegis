import subprocess
import json
import time

def test_get_start_apps():
    try:
        result = subprocess.run(["powershell", "-Command", "Get-StartApps | ConvertTo-Json"], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout:
            apps = json.loads(result.stdout)
            print("Looking for PWAs or specific apps...")
            for app in apps:
                name = app.get("Name", "").lower()
                if "obsidian" in name or "whatsapp" in name or "instagram" in name or "calendar" in name or "chrome" in name:
                    print(f"Name: {app.get('Name')}, AppID: {app.get('AppID')}")
    except Exception as e:
        print(f"Error: {e}")

test_get_start_apps()
