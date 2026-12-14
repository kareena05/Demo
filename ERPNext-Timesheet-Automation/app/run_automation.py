
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path("/automation")
APP_DIR = BASE_DIR / "app"


def run_step(title, script):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    result = subprocess.run(
        [sys.executable, str(APP_DIR / script)],
        cwd=str(BASE_DIR)
    )

    if result.returncode != 0:
        print(f"\nFAILED: {title}")
        print("Automation stopped. No further steps will run.")
        sys.exit(result.returncode)


def main():
    print("\nERPNext TIMESHEET AUTOMATION")
    print("=" * 60)

    # 1. Download latest Excel
    run_step(
        "STEP 1: Downloading Excel from SharePoint",
        "download_sharepoint.py"
    )

    # 2. Prepare and preview Timesheets
    run_step(
        "STEP 2: Preparing Timesheet Preview",
        "prepare_timesheets.py"
    )

    # 3. Ask for confirmation
    print("\n" + "=" * 60)
    print("PREVIEW COMPLETED")
    print("=" * 60)

    confirmation = input(
        "\nHave you reviewed the preview and want to create "
        "Draft Timesheets? (yes/no): "
    ).strip().lower()

    if confirmation not in ("yes", "y"):
        print("\nCreation cancelled. No Timesheets were created.")
        return

    # 4. Create and verify Draft Timesheets
    run_step(
        "STEP 3: Creating Draft Timesheets",
        "create_timesheets.py"
    )

    print("\n" + "=" * 60)
    print("AUTOMATION COMPLETED SUCCESSFULLY")
    print("Please verify and manually submit Timesheets in ERPNext.")
    print("=" * 60)


if __name__ == "__main__":
    main()
