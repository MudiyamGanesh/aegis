import subprocess
import json

def test_get_start_apps():
    try:
        # Get-StartApps outputs Name and AppID
        result = subprocess.run(["powershell", "-Command", "Get-StartApps | ConvertTo-Json"], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout:
            apps = json.loads(result.stdout)
            print(f"Get-StartApps found {len(apps)} apps.")
            for app in apps[:10]:
                print(f"Name: {app.get('Name')}, AppID: {app.get('AppID')}")
    except Exception as e:
        print(f"Error: {e}")

test_get_start_apps()
