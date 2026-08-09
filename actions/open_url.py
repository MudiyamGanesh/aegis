import time
import webbrowser

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class OpenURLAction(BaseAction):
    """
    Opens a URL in the user's default web browser.
    """

    def validate(self) -> None:
        url = self.parameters.get("url")
        if not url:
            raise ValidationError(
                f"Action '{self.name}' (open_url) missing required parameter 'url'."
            )
        # Normalize simple domain URL formats to http/https if protocol omitted
        if not (
            url.startswith("http://")
            or url.startswith("https://")
            or url.startswith("mailto:")
            or url.startswith("file://")
        ):
            self.parameters["url"] = "http://" + url

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        url = self.parameters["url"]
        
        try:
            webbrowser.open(url)
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Opened URL: {url}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to open URL {url}: {str(e)}",
                duration=duration
            )
