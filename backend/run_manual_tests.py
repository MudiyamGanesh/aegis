import time
import httpx
import subprocess
import ctypes
import json
import asyncio
import urllib.parse
from app.providers.browser import _get_window_titles

def close_window_by_title_substring(substring):
    EnumWindows = ctypes.windll.user32.EnumWindows
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    GetWindowText = ctypes.windll.user32.GetWindowTextW
    GetWindowTextLength = ctypes.windll.user32.GetWindowTextLengthW
    IsWindowVisible = ctypes.windll.user32.IsWindowVisible
    PostMessage = ctypes.windll.user32.PostMessageW
    WM_CLOSE = 0x0010

    def callback(hwnd, lParam):
        if IsWindowVisible(hwnd):
            length = GetWindowTextLength(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                GetWindowText(hwnd, buff, length + 1)
                title = buff.value
                if substring.lower() in title.lower():
                    print(f"Closing window: {title}")
                    PostMessage(hwnd, WM_CLOSE, 0, 0)
        return True

    EnumWindows(EnumWindowsProc(callback), 0)

async def test_case_1():
    print("--- MANUAL TEST 1: Request closed, Repo open ---")
    close_window_by_title_substring("MudiyamGanesh")
    time.sleep(2)
    # Open repository
    subprocess.Popen(["start", "chrome", "https://github.com/MudiyamGanesh/aegis"], shell=True)
    time.sleep(4)
    
    # Launch Workspace Test 1
    # Assuming Test 1 is workspace 1
    # We will just execute the specific Website resource by mocking the request or just executing the workspace
    # Since workspace ID might be unknown, let's fetch it.
    async with httpx.AsyncClient() as client:
        resp = await client.get("http://127.0.0.1:8000/workspaces")
        workspaces = resp.json()
        test1 = next((w for w in workspaces if w["name"] == "Test 1"), None)
        if not test1:
            print("Workspace Test 1 not found")
            return
            
        print(f"Executing Workspace {test1['name']}...")
        exec_resp = await client.post(f"http://127.0.0.1:8000/workspaces/{test1['id']}/execute", timeout=60.0)
        print("Execution finished.")
        result = exec_resp.json()
        
        my_website = next((r for r in result["resource_results"].values() if r["resource_name"] == "My Website"), None)
        print(f"My Website Result: {my_website['status']}")
        
        # Check window titles
        titles = _get_window_titles()
        profile_open = any("mudiyamganesh (ganesh" in t.lower() or ("mudiyamganesh" in t.lower() and "aegis" not in t.lower()) for t in titles)
        repo_open = any("aegis" in t.lower() and "mudiyamganesh" in t.lower() for t in titles)
        print(f"Profile Open: {profile_open}, Repo Open: {repo_open}")
        return my_website['status'] == "READY" and profile_open and repo_open

async def test_case_2():
    print("\n--- MANUAL TEST 2: Both open -> Launch again ---")
    # Both are already open from Test 1
    time.sleep(2)
    async with httpx.AsyncClient() as client:
        resp = await client.get("http://127.0.0.1:8000/workspaces")
        workspaces = resp.json()
        test1 = next((w for w in workspaces if w["name"] == "Test 1"), None)
        
        print("Executing again...")
        exec_resp = await client.post(f"http://127.0.0.1:8000/workspaces/{test1['id']}/execute", timeout=60.0)
        result = exec_resp.json()
        my_website = next((r for r in result["resource_results"].values() if r["resource_name"] == "My Website"), None)
        print(f"My Website Result: {my_website['status']}")
        
        # Check if duplicated by counting profile titles
        titles = _get_window_titles()
        profile_count = sum(1 for t in titles if "mudiyamganesh" in t.lower() and "aegis" not in t.lower())
        print(f"Profile Windows Count: {profile_count} (Should be 1)")
        return my_website['status'] == "READY" and profile_count == 1

async def test_case_3():
    print("\n--- MANUAL TEST 3: Close profile, keep repo -> Launch ---")
    # Close profile
    close_window_by_title_substring("MudiyamGanesh (Ganesh")
    # Or just "MudiyamGanesh - GitHub"
    titles = _get_window_titles()
    for t in titles:
        if "mudiyamganesh" in t.lower() and "aegis" not in t.lower():
            close_window_by_title_substring(t)
    
    time.sleep(2)
    async with httpx.AsyncClient() as client:
        resp = await client.get("http://127.0.0.1:8000/workspaces")
        workspaces = resp.json()
        test1 = next((w for w in workspaces if w["name"] == "Test 1"), None)
        
        exec_resp = await client.post(f"http://127.0.0.1:8000/workspaces/{test1['id']}/execute", timeout=60.0)
        result = exec_resp.json()
        my_website = next((r for r in result["resource_results"].values() if r["resource_name"] == "My Website"), None)
        print(f"My Website Result: {my_website['status']}")
        
        titles = _get_window_titles()
        profile_count = sum(1 for t in titles if "mudiyamganesh" in t.lower() and "aegis" not in t.lower())
        print(f"Profile Windows Count: {profile_count}")
        return my_website['status'] == "READY" and profile_count == 1

async def test_case_4():
    print("\n--- MANUAL TEST 4: Both open -> Multiple Launches ---")
    async with httpx.AsyncClient() as client:
        resp = await client.get("http://127.0.0.1:8000/workspaces")
        test1 = next((w for w in resp.json() if w["name"] == "Test 1"), None)
        
        for i in range(2):
            await client.post(f"http://127.0.0.1:8000/workspaces/{test1['id']}/execute", timeout=60.0)
            
        titles = _get_window_titles()
        profile_count = sum(1 for t in titles if "mudiyamganesh" in t.lower() and "aegis" not in t.lower())
        print(f"Profile Windows Count: {profile_count} (Should be 1)")
        return profile_count == 1

if __name__ == "__main__":
    async def run_all():
        r1 = await test_case_1()
        print(f"Test 1 Passed: {r1}")
        r2 = await test_case_2()
        print(f"Test 2 Passed: {r2}")
        r3 = await test_case_3()
        print(f"Test 3 Passed: {r3}")
        r4 = await test_case_4()
        print(f"Test 4 Passed: {r4}")
    
    asyncio.run(run_all())
