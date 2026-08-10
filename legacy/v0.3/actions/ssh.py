import shutil
import socket
import subprocess
import time

import paramiko

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class SSHAction(BaseAction):
    """
    Verifies SSH connectivity to a remote host.
    """

    def validate(self) -> None:
        host = self.parameters.get("host")
        username = self.parameters.get("username")
        port = self.parameters.get("port", 22)
        
        if not host:
            raise ValidationError(
                f"Action '{self.name}' (ssh) missing required parameter 'host'."
            )
        if not username:
            raise ValidationError(
                f"Action '{self.name}' (ssh) missing required parameter 'username'."
            )
            
        try:
            port_int = int(port)
            if not (1 <= port_int <= 65535):
                raise ValueError()
            self.parameters["port"] = port_int
        except (ValueError, TypeError):
            raise ValidationError(
                f"Invalid SSH port: {port}. Must be an integer between 1 and 65535."
            )
            
        # Check if native OpenSSH client is available
        if not shutil.which("ssh"):
            raise ValidationError(
                "Native SSH client (ssh.exe) could not be found on PATH."
            )

        timeout = self.parameters.get("timeout", 60)
        try:
            timeout_int = int(timeout)
            if timeout_int <= 0:
                raise ValueError()
            self.parameters["timeout"] = timeout_int
        except (ValueError, TypeError):
            raise ValidationError(
                f"SSH retry 'timeout' must be a positive integer. Found: {timeout}"
            )

        delay = self.parameters.get("delay", 5)
        try:
            delay_int = int(delay)
            if delay_int <= 0:
                raise ValueError()
            self.parameters["delay"] = delay_int
        except (ValueError, TypeError):
            raise ValidationError(
                f"SSH retry 'delay' must be a positive integer. Found: {delay}"
            )

        password = self.parameters.get("password")
        if password is not None:
            self.parameters["password"] = str(password)

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        host = self.parameters["host"]
        username = self.parameters["username"]
        port = self.parameters["port"]
        timeout = self.parameters.get("timeout", 240)
        delay = self.parameters.get("delay", 5)
        password = self.parameters.get("password")
        
        attempt = 1
        last_error_message = ""
        
        while True:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                if password:
                    client.connect(
                        hostname=host,
                        port=port,
                        username=username,
                        password=password,
                        timeout=3,
                        allow_agent=True,
                        look_for_keys=True
                    )
                else:
                    client.connect(
                        hostname=host,
                        port=port,
                        username=username,
                        timeout=3,
                        allow_agent=True,
                        look_for_keys=True
                    )
                
                # Connection and authentication succeeded!
                client.close()
                duration = time.perf_counter() - start_time
                return ActionResult(
                    success=True,
                    message=f"SSH verification succeeded after {attempt} attempt(s). Host {host}:{port} is reachable for user '{username}'.",
                    duration=duration
                )
            except paramiko.AuthenticationException:
                last_error_message = f"Authentication failed for user '{username}'."
            except socket.timeout:
                last_error_message = "Connection attempt timed out."
            except (paramiko.SSHException, socket.error) as e:
                err_str = str(e).lower()
                if "connection refused" in err_str:
                    last_error_message = "Connection refused (SSH service starting/inactive)."
                else:
                    last_error_message = str(e)
            finally:
                try:
                    client.close()
                except Exception:
                    pass
                
            elapsed = time.perf_counter() - start_time
            if elapsed >= timeout:
                break
                
            time.sleep(delay)
            attempt += 1

        duration = time.perf_counter() - start_time
        return ActionResult(
            success=False,
            message=f"SSH connection failed to {host}:{port} after {duration:.1f}s ({attempt} attempts). Last error: {last_error_message}",
            duration=duration
        )
