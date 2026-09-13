import asyncio
from app.discovery.application import discover_applications

apps = discover_applications()
for app in apps:
    if "code" in app.display_name.lower():
        print(f"Name: {app.display_name}, Path: {app.executable_path}, Source: {app.source}, Type: {app.app_type}")
