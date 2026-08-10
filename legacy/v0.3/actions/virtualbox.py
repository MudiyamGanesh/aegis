import os
import shutil
import subprocess
import time
import winreg
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class VirtualBoxAction(BaseAction):
    """
    Starts a VirtualBox virtual machine.
    """

    def _find_vboxmanage(self) -> str | None:
        """
        Attempts to locate the VBoxManage.exe executable on Windows.
        """
        # 1. Search PATH
        for exe in ["VBoxManage", "VBoxManage.exe"]:
            path = shutil.which(exe)
            if path:
                return path

        # 2. Check Registry
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Oracle\VirtualBox") as key:
                install_dir, _ = winreg.QueryValueEx(key, "InstallDir")
                vboxmanage_path = Path(install_dir) / "VBoxManage.exe"
                if vboxmanage_path.exists():
                    return str(vboxmanage_path)
        except Exception:
            pass

        # 3. Check default installation directory
        default_path = Path("C:/Program Files/Oracle/VirtualBox/VBoxManage.exe")
        if default_path.exists():
            return str(default_path)

        return None

    def validate(self) -> None:
        machine = self.parameters.get("machine")
        if not machine:
            raise ValidationError(
                f"Action '{self.name}' (virtualbox) missing required parameter 'machine'."
            )
            
        vboxmanage = self._find_vboxmanage()
        if not vboxmanage:
            raise ValidationError(
                "VirtualBox (VBoxManage.exe) could not be discovered on this machine."
            )
            
        # Verify VM exists/is registered
        try:
            result = subprocess.run(
                [vboxmanage, "list", "vms"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            # The list vms output is in format: "VM Name" {UUID}
            if f'"{machine}"' not in result.stdout:
                raise ValidationError(
                    f"VirtualBox machine '{machine}' is not registered on this system."
                )
        except subprocess.CalledProcessError as e:
            raise ValidationError(
                f"Failed to query VirtualBox VMs: {e.stderr.strip()}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        machine = self.parameters["machine"]
        vboxmanage = self._find_vboxmanage()
        
        if not vboxmanage:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message="VBoxManage not found during execution.",
                duration=duration
            )
            
        try:
            # Check if already running
            run_check = subprocess.run(
                [vboxmanage, "list", "runningvms"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            if f'"{machine}"' in run_check.stdout:
                duration = time.perf_counter() - start_time
                return ActionResult(
                    success=True,
                    message=f"VirtualBox machine '{machine}' is already running.",
                    duration=duration
                )
                
            # Start VM
            result = subprocess.run(
                [vboxmanage, "startvm", machine],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            
            # Send Enter key scancodes to VM after short delays to bypass GRUB selection menu/countdown
            # Scancodes: 1c (make/press Enter), 9c (break/release Enter)
            for delay in [2.0, 4.0]:
                try:
                    time.sleep(2.0 if delay == 2.0 else delay - 2.0)
                    subprocess.run(
                        [vboxmanage, "controlvm", machine, "keyboardputscancode", "1c", "9c"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        check=True
                    )
                except Exception:
                    # Ignore failures in sending scancodes (e.g. if VM state is transitioning)
                    pass

            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"VirtualBox machine '{machine}' started successfully: {result.stdout.strip()}",
                duration=duration
            )
        except subprocess.CalledProcessError as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to start VirtualBox machine: {e.stderr.strip()}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to execute VM action: {str(e)}",
                duration=duration
            )
