
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from openpyxl import load_workbook


BASE_DIR = Path("/automation")
BROWSER_DATA = BASE_DIR / "browser-data"
DATA_DIR = BASE_DIR / "data"
TARGET_FILE = DATA_DIR / "task.xlsx"
TEMP_FILE = DATA_DIR / "task_download.xlsx"

SHAREPOINT_URL = (
    "https://naapbooks-my.sharepoint.com/:x:/r/personal/"
    "karina_b_naapbooks_com/_layouts/15/Doc.aspx"
    "?sourcedoc=%7B046D25F5-5445-487F-99D9-AB71FF20C2E9%7D"
    "&file=task.xlsx&action=default&mobileredirect=true&DefaultItemOpen=1"
)

EXPECTED_COLUMNS = [
    "date",
    "day",
    "project",
    "taskname",
    "description",
    "from time",
    "to time",
]


def validate_excel(file_path):
    workbook = load_workbook(file_path, read_only=True, data_only=True)

    try:
        if "Sheet5" not in workbook.sheetnames:
            raise ValueError("Worksheet 'Sheet5' was not found.")

        worksheet = workbook["Sheet5"]

        headers = [
            str(cell.value).strip().lower()
            if cell.value is not None else ""
            for cell in worksheet[1]
        ]

        missing = [
            column for column in EXPECTED_COLUMNS
            if column not in headers
        ]

        if missing:
            raise ValueError(
                f"Missing Excel columns: {', '.join(missing)}"
            )

        print("Excel validation successful.")
        print(f"Worksheet: Sheet5")
        print(f"Columns: {', '.join(headers)}")

    finally:
        workbook.close()


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not BROWSER_DATA.exists():
        raise FileNotFoundError("Saved browser profile was not found.")

    print("Opening saved Microsoft browser session...")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(BROWSER_DATA),
            headless=True,
            accept_downloads=True,
            viewport={"width": 1280, "height": 720},
            args=["--no-sandbox"],
)

        try:
            page = context.pages[0] if context.pages else context.new_page()

            downloads = []
            page.on("download", lambda d: downloads.append(d))
            print("Opening SharePoint Excel file...")

            download = None

            # First attempt: use SharePoint's direct download option.
            try:
                with page.expect_download(timeout=30000) as download_info:
                    page.goto(
                        SHAREPOINT_URL + "&download=1",
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                download = download_info.value

            except Exception:
                print("Direct download did not start.")
                print("Trying File -> Create a Copy -> Download a Copy...")

                page.goto(SHAREPOINT_URL, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(10000)

                # Open File
                # Step 1: Open File menu
                page.mouse.click(30, 64)
                page.wait_for_timeout(1000)

                # Step 2: Hover over Create a Copy
                page.mouse.move(95, 243)
                page.wait_for_timeout(1500)

                # Step 3: Move horizontally into the submenu
                # Keep the same Y coordinate so hover doesn't disappear.
                page.mouse.move(270, 243, steps=10)
                page.wait_for_timeout(500)

                # Step 4: Move vertically onto Download a Copy
                page.mouse.move(350, 281, steps=10)
                page.wait_for_timeout(500)

                page.screenshot(
                    path="/automation/logs/before_download_click.png"
                )

                # Step 5: Click without moving the mouse again
                with page.expect_download(timeout=60000) as download_info:
                    page.mouse.click(350, 281)

                download = download_info.value

                print("Download detected:", download.suggested_filename)
                

                print("Before and after screenshots saved.")
                print("Downloads detected:", len(downloads))


            if not download:
                raise RuntimeError("SharePoint did not provide a download.")

            print(f"Downloaded file: {download.suggested_filename}")

            download.save_as(str(TEMP_FILE))

            # Validate before replacing the existing Excel file.
            validate_excel(TEMP_FILE)

            TEMP_FILE.replace(TARGET_FILE)

            print("------------------------------------")
            print("SharePoint Excel downloaded successfully!")
            print(f"Saved to: {TARGET_FILE}")
            print("------------------------------------")

        finally:
            context.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        TEMP_FILE.unlink(missing_ok=True)
        print(f"DOWNLOAD FAILED: {error}")
        raise
