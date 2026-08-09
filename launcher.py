"""
Main GUI Launcher entry point for Aegis.
"""

import sys

# Add project root to path if needed (standard Python lookup should handle it)
from ui.splash import SplashWindow
from ui.launcher import AegisApp


def main() -> None:
    """
    Entry point that initializes and schedules the splash screen and launcher GUI.
    """
    try:
        # 1. Show Splash Screen (blocks until it self-destructs after 1500ms)
        splash = SplashWindow(duration_ms=1500)
        splash.mainloop()

        # 2. Show Main Launcher/Progress application
        app = AegisApp()
        app.mainloop()
    except Exception as e:
        print(f"Critical Error: Aegis launcher crashed: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
