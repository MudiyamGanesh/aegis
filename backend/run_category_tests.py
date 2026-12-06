"""
Readable category verification runner for Aegis.
Run with: python run_category_tests.py
"""
import subprocess
import sys


CATEGORIES = [
    ("test_category_1_generic_application_notepad", "Generic Application (notepad.exe)"),
    ("test_category_2_packaged_application_windows_terminal", "Packaged Application (WindowsTerminal.exe)"),
    ("test_category_3_browser_website_url", "Browser / Website (chrome.exe / msedge.exe)"),
    ("test_category_4_command_execution", "Command Execution (cmd.exe / echo)"),
    ("test_category_5_local_file_and_folder", "Local File / Folder (explorer.exe / handler)"),
    ("test_category_6_sequence_continues_when_one_process_fails", "Failure Isolation & Sequence Continuation"),
]


def main() -> int:
    print("=" * 64)
    print("Aegis Category Verification Suite")
    print("=" * 64)

    all_passed = True
    for test_name, label in CATEGORIES:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", f"tests/test_categories_e2e.py::{test_name}", "-q"],
            capture_output=True,
            text=True,
        )
        ok = proc.returncode == 0
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label}")
        if not ok:
            all_passed = False
            print(proc.stdout)
            print(proc.stderr)

    print("=" * 64)
    print("RESULT:", "ALL CATEGORIES PASSED" if all_passed else "SOME CATEGORIES FAILED")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
