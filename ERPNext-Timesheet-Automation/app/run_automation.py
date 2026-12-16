
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path("/automation")
APP_DIR = BASE_DIR / "app"


def run_step(title, script):
    print("\n" + "=" * 65, flush=True)
    print(title, flush=True)
    print("=" * 65, flush=True)

    result = subprocess.run(
        [sys.executable, "-u", str(APP_DIR / script)],
        cwd=str(BASE_DIR)
    )

    if result.returncode != 0:
        print(f"\nFAILED: {title}", flush=True)
        print("The workflow has stopped.", flush=True)
        sys.exit(result.returncode)

    print(f"\nCOMPLETED: {title}", flush=True)


def get_confirmation():
    print("\n" + "=" * 65, flush=True)
    print("PREVIEW REVIEW REQUIRED", flush=True)
    print("Review the preview above.", flush=True)
    print("=" * 65, flush=True)

    while True:
        answer = input(
            "\nDo you want to create Draft Timesheets? (y/n): "
        ).strip().lower()

        if answer in ("y", "yes"):
            return True

        if answer in ("n", "no"):
            return False

        print("Invalid input. Please enter y or n.", flush=True)


def main():
    print("\nERPNext TIMESHEET AUTOMATION", flush=True)

    run_step(
        "STEP 1: Checking ERPNext and SharePoint login sessions",
        "ensure_sessions.py"
    )

    run_step(
        "STEP 2: Downloading Excel from SharePoint",
        "download_sharepoint.py"
    )

    run_step(
        "STEP 3: Preparing Timesheet Preview",
        "prepare_timesheets.py"
    )

    if not get_confirmation():
        print("\nCancelled. No Timesheets were created.", flush=True)
        return

    run_step(
        "STEP 4: Creating Draft Timesheets",
        "create_timesheets.py"
    )

    print("\nWORKFLOW COMPLETED", flush=True)
    print("Timesheets are Draft only. Submit them manually.", flush=True)


if __name__ == "__main__":
    main()
