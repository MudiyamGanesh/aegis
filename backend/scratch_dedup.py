import asyncio
from app.discovery.application import discover_applications, AppRecord
import os

def normalize_app_name(name: str) -> str:
    name = name.lower()
    for drop in ["microsoft ", " (user)", " (x64)", " (x86)"]:
        name = name.replace(drop, "")
    return name.strip()

apps = discover_applications()
final_apps = []

deduped = {}
for app in apps:
    key = normalize_app_name(app.display_name)
    if key not in deduped:
        deduped[key] = app
    else:
        existing = deduped[key]
        existing_is_abs = os.path.isabs(existing.executable_path) and existing.executable_path.lower().endswith('.exe')
        new_is_abs = os.path.isabs(app.executable_path) and app.executable_path.lower().endswith('.exe')
        
        if new_is_abs and not existing_is_abs:
            # Transfer the cleaner name from existing (which was likely start_menu)
            app.display_name = existing.display_name if len(existing.display_name) < len(app.display_name) else app.display_name
            deduped[key] = app
        elif not new_is_abs and not existing_is_abs:
            if app.source == "start_menu":
                deduped[key] = app

for app in deduped.values():
    if "code" in app.display_name.lower():
        print(f"Name: {app.display_name}, Path: {app.executable_path}, Source: {app.source}")
