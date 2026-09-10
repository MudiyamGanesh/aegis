import subprocess

def test_launch_pwa():
    try:
        app_id = "Chrome._crx_kjbdgfilnfpgamdcdgpehopbep" # Google Calendar
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"])
        print("Launched successfully")
    except Exception as e:
        print(f"Error: {e}")

test_launch_pwa()
