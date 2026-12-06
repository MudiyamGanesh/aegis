import copy
import os
import re
from typing import Optional, List, Any
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.domain.context import Context, ContextType
from app.storage.registry import app_registry


def _resolve_desktop_executable(app_record, executable_path: str) -> Optional[str]:
    """
    Attempts to resolve an absolute desktop executable path for an application
    configured as shell:AppsFolder/<AUMID>.
    """
    if not executable_path.startswith("shell:AppsFolder"):
        return executable_path

    # 1. Check in-memory registry for desktop app with same ID or display name
    if app_record:
        for reg_app in app_registry._apps.values():
            if not reg_app.identity.executable_path.startswith("shell:AppsFolder"):
                if reg_app.identity.id == app_record.identity.id or reg_app.identity.display_name.lower() == app_record.identity.display_name.lower():
                    return reg_app.identity.executable_path

    # 2. Check Windows App Paths registry for AUMID executable name
    try:
        import winreg
        candidates = []
        aumid = executable_path.replace("shell:AppsFolder\\", "").replace("shell:AppsFolder/", "")
        parts = aumid.split('.')
        for i, p in enumerate(parts):
            if p.upper() == "EXE" and i > 0:
                candidates.append(f"{parts[i-1]}.exe")
        if app_record and app_record.identity.display_name:
            candidates.append(f"{app_record.identity.display_name.replace(' ', '')}.exe")
            candidates.append(f"{app_record.identity.display_name.lower()}.exe")

        hives = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths")
        ]
        for c in candidates:
            for hive, subkey in hives:
                try:
                    with winreg.OpenKey(hive, f"{subkey}\\{c}") as key:
                        val, _ = winreg.QueryValueEx(key, "")
                        if val and isinstance(val, str):
                            clean_val = os.path.abspath(val.strip('"').strip("'"))
                            if os.path.exists(clean_val):
                                return clean_val
                except Exception:
                    pass
    except Exception:
        pass

    # 3. Fallback: discover_applications
    try:
        from app.discovery.application import discover_applications
        for d_app in discover_applications():
            if not d_app.identity.executable_path.startswith("shell:AppsFolder"):
                if app_record and (d_app.identity.id == app_record.identity.id or d_app.identity.display_name.lower() == app_record.identity.display_name.lower()):
                    return d_app.identity.executable_path
    except Exception:
        pass

    return None


class IntentResolver:
    """
    Translates user-facing resource intents into concrete provider execution resources.
    This separates the domain model the user configures from the execution engine's requirements.
    """

    @staticmethod
    def resolve_workspace(workspace: Workspace) -> Workspace:
        """
        Takes a workspace containing user intents and returns a NEW Workspace 
        instance containing concrete execution resources, preserving other properties.
        """
        resolved_ws = copy.deepcopy(workspace)
        resolved_resources = []
        
        for res in resolved_ws.resources:
            resolved_resources.append(IntentResolver.resolve_resource(res))
            
        resolved_ws.resources = resolved_resources
        return resolved_ws

    @staticmethod
    def resolve_resource(res: Resource) -> Resource:
        """
        Translates a single user intent into a concrete executable Resource.
        """
        intent = res.resource_type.lower()
        
        provider_type = res.provider_type
        config = copy.deepcopy(res.config)
        desired_state = res.desired_state
        
        # Resolve Context (supports both new Context model and legacy config)
        context = res.context or Context.from_legacy(config)
        
        if intent in ("application", "application_context", "application_project"):
            app_id = config.get("app_id")
            app_path = config.get("app_path")
            
            project_path = config.get("project_path")
            target_path = None
            if context:
                if context.path:
                    target_path = context.path
                elif context.url:
                    target_path = context.url
                elif context.vault_name:
                    target_path = context.path or context.vault_name
            if not target_path:
                target_path = project_path or config.get("path")
            
            executable = None
            app_record = None
            
            if app_id:
                app_record = app_registry.get(app_id)
                if not app_record:
                    # Legacy workspaces might use a different ID.
                    # Attempt to recover by running discovery and matching by display_name slug or checking if it matches an alias.
                    from app.discovery.application import discover_applications
                    for d_app in discover_applications():
                        if app_id.replace('.', '').replace('-', '') in d_app.identity.id.replace('-', '') or d_app.identity.id.replace('-', '') in app_id.replace('.', '').replace('-', ''):
                            app_record = d_app
                            app_registry.register(d_app)
                            break
                            
                if app_record and app_record.is_valid:
                    executable = app_record.identity.executable_path
                    config["display_name"] = app_record.identity.display_name
            
            # Fallback to app_path or executable if app_id wasn't found/valid.
            if not executable:
                raw_exec = app_path or config.get("executable")
                if isinstance(raw_exec, str) and raw_exec.strip():
                    executable = raw_exec.strip().strip('"').strip("'")
                
            if not executable:
                raise ValueError(f"Application intent missing valid app_id or app_path for resource {res.id}")
                
            existing_args = config.get("args")
            if isinstance(existing_args, list):
                args = list(existing_args)
            elif isinstance(existing_args, str):
                args = [existing_args]
            else:
                args = []

            target_path_clean = None
            if target_path and isinstance(target_path, str):
                raw_path = target_path.strip().strip('"').strip("'")
                if not re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*://', raw_path):
                    target_path_clean = os.path.normpath(raw_path)
                else:
                    target_path_clean = raw_path

            if target_path_clean and target_path_clean not in args:
                args.append(target_path_clean)

            if context and context.documents:
                for doc in context.documents:
                    if doc and isinstance(doc, str):
                        doc_clean = os.path.normpath(doc.strip().strip('"').strip("'"))
                        if doc_clean not in args:
                            args.append(doc_clean)

            command_line = None
            if target_path_clean and app_record:
                is_folder = False
                if context and context.is_folder is not None:
                    is_folder = context.is_folder
                elif os.path.exists(target_path_clean):
                    is_folder = os.path.isdir(target_path_clean)
                    
                template = None
                if is_folder and app_record.capabilities.folder_template:
                    template = app_record.capabilities.folder_template
                elif not is_folder and app_record.capabilities.file_template:
                    template = app_record.capabilities.file_template
                    
                if template:
                    # Windows command templates use %1, %V, %L, or %W for the path.
                    # Match placeholder whether already quoted ("%1") or unquoted (%1).
                    # Using a callable lambda replacement guarantees that backslashes
                    # in Windows paths (\w, \t, \1, etc.) are never parsed as regex escapes.
                    pattern = r'(?i)"?%[1vlw\*]"?'
                    command_line = re.sub(pattern, lambda _: f'"{target_path_clean}"', template)
                
            if executable.startswith("shell:AppsFolder") and args:
                resolved_abs = _resolve_desktop_executable(app_record, executable)
                if resolved_abs:
                    executable = resolved_abs
                else:
                    raise ValueError(
                        f"Application '{res.name}' is configured as a Windows Store app (shell:AppsFolder). "
                        "Passing a Context or arguments is not supported for this application type. "
                        "Please configure it manually using its absolute executable path."
                    )

            if context:
                config["context"] = context.model_dump()

            if executable.startswith("shell:AppsFolder"):
                provider_type = "packaged_application"
                config["executable"] = executable
                desired_state = DesiredState.RUNNING
            else:
                provider_type = "generic_application"
                config["executable"] = executable
                config["args"] = args
                if command_line:
                    config["command_line"] = command_line
                desired_state = DesiredState.RUNNING
                
        elif intent in ("website", "browser_website", "browser_profile_website", "browser_profile_group"):
            url = config.get("url")
            browser = config.get("browser")
            profile = config.get("profile")
            group = config.get("group") or config.get("group_name")

            if context:
                if not url and context.url:
                    url = context.url
                if not browser and context.browser:
                    browser = context.browser
                if not profile and context.profile:
                    profile = context.profile
                if not group and context.group:
                    group = context.group

            if not url and not group:
                raise ValueError(f"Website/Browser intent requires 'url' or 'group' for resource {res.id}")

            provider_type = "browser"
            new_config = {}
            if url:
                new_config["url"] = url
            if browser:
                new_config["browser"] = browser
            if profile:
                new_config["profile"] = profile
            if group:
                new_config["group"] = group

            if not context:
                if profile and group:
                    context = Context(context_type=ContextType.BROWSER_PROFILE_GROUP, browser=browser, profile=profile, group=group)
                elif profile and url:
                    context = Context(context_type=ContextType.BROWSER_PROFILE_WEBSITE, browser=browser, profile=profile, url=url)
                elif browser and url:
                    context = Context(context_type=ContextType.BROWSER_WEBSITE, browser=browser, url=url)
                elif url:
                    context = Context(context_type=ContextType.WEBSITE, url=url)

            if context:
                new_config["context"] = context.model_dump()

            config = new_config
            desired_state = DesiredState.RUNNING
            
        elif intent in ("file", "folder", "local_file"):
            path = config.get("path")
            if not path and context and context.path:
                path = context.path
            if not path:
                raise ValueError(f"{intent.capitalize()} intent requires 'path' for resource {res.id}")
            clean_path = os.path.normpath(path.strip().strip('"').strip("'"))
            provider_type = "local_file"
            config = {"path": clean_path}
            if context:
                config["context"] = context.model_dump()
            desired_state = DesiredState.READY
            
        elif intent == "command":
            cmd = config.get("command")
            if not cmd:
                raise ValueError(f"Command intent requires 'command' for resource {res.id}")
            provider_type = "command"
            # config already has 'command' and optionally 'cwd'
            desired_state = DesiredState.READY
            
        retry_policy = copy.deepcopy(res.retry_policy)
        if provider_type in ("packaged_application", "browser"):
            if retry_policy.max_attempts < 15:
                retry_policy.max_attempts = 15
                
        # Return a modified resource containing the concrete provider config and preserved context
        return Resource(
            id=res.id,
            name=res.name,
            resource_type=intent,
            provider_type=provider_type,
            config=config,
            desired_state=desired_state,
            required=res.required,
            retry_policy=retry_policy,
            context=context
        )
