
from pathlib import Path
from playwright.sync_api import sync_playwright

BROWSER_DATA = "/automation/browser-data"

print("====================================")
print(" ERPNext Timesheet Automation")
print("====================================")

with sync_playwright() as playwright:

    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=False,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    print("\nOpening ERPNext...")

    page.goto(
        "https://erp.naapbooks.com",
        wait_until="domcontentloaded",
        timeout=60000
    )

    print("ERPNext URL:", page.url)
    print("Page title:", page.title())

    print("\n====================================")
    print("Please log in manually.")
    print("After successful login, return here.")
    print("Press ENTER to save your session.")
    print("====================================")

    input()

    context.close()

    print("\nBrowser session saved successfully!")
