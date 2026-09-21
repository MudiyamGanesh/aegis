import copy
from typing import Optional
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.storage.registry import app_registry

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
        # Create a deep copy of the workspace so we don't modify the saved model in memory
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
        from app.domain.context import Context, ContextType
        context = res.context or Context.from_legacy(config)
        
        if intent in ("application", "application_context", "application_project"):
            app_id = config.get("app_id")
            app_path = config.get("app_path")
            
            project_path = config.get("project_path")
            target_path = context.path if (context and context.path) else project_path
            
            executable = None
            app_record = None
            
            if app_id:
                app_record = app_registry.get(app_id)
                if not app_record:
                    # Legacy workspaces might use a different ID.
                    # Attempt to recover by running discovery and matching by display_name slug or checking if it matches an alias.
                    from app.discovery.application import discover_applications
                    for d_app in discover_applications():
                        # If the old app_id is a substring or vice versa (e.g. microsoft.visualstudiocode vs visual-studio-code)
                        if app_id.replace('.', '').replace('-', '') in d_app.identity.id.replace('-', '') or d_app.identity.id.replace('-', '') in app_id.replace('.', '').replace('-', ''):
                            app_record = d_app
                            app_registry.register(d_app)
                            break
                            
                if app_record and app_record.is_valid:
                    executable = app_record.identity.executable_path
                    config["display_name"] = app_record.identity.display_name
            
            # Fallback to app_path if app_id wasn't found/valid, but we really want an executable.
            if not executable and app_path:
                executable = app_path.strip('"')
                
            if not executable:
                raise ValueError(f"Application intent missing valid app_id or app_path for resource {res.id}")
                
            args = []
            command_line = None
            if target_path:
                target_path_clean = target_path.strip('"')
                args.append(target_path_clean)
                
                if app_record:
                    import os
                    import re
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
                        # Windows command templates use %1, %V, %L, or %W for the path
                        command_line = re.sub(r'(?i)%[1vlw]', f'"{target_path_clean}"', template)
                        # If the template already wrapped it in quotes, fix the double quotes
                        command_line = command_line.replace('""', '"')
                
            if executable.startswith("shell:AppsFolder") and args:
                # Arguments cannot be passed to shell:AppsFolder. Try to find the absolute path.
                found_absolute = False
                if app_record:
                    from app.discovery.application import discover_applications
                    for d_app in discover_applications():
                        if not d_app.identity.executable_path.startswith("shell:AppsFolder"):
                            if d_app.identity.id == app_record.identity.id or d_app.identity.display_name.lower() == app_record.identity.display_name.lower():
                                executable = d_app.identity.executable_path
                                found_absolute = True
                                break
                
                if not found_absolute:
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
                # Normal desktop application
                provider_type = "generic_application"
                config["executable"] = executable
                config["args"] = args
                if command_line:
                    config["command_line"] = command_line
                desired_state = DesiredState.RUNNING
                
        elif intent in ("website", "browser_website"):
            url = config.get("url")
            browser = config.get("browser")
            if not url:
                raise ValueError(f"Website intent requires 'url' for resource {res.id}")
            provider_type = "browser"
            config = {"url": url}
            if browser:
                config["browser"] = browser
            desired_state = DesiredState.RUNNING
            
        elif intent == "file":
            path = config.get("path")
            if not path:
                raise ValueError(f"File intent requires 'path' for resource {res.id}")
            provider_type = "local_file"
            config = {"path": path.strip('"')}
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
