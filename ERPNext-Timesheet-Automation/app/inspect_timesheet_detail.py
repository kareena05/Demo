
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
TIMESHEET_ID = "TS-2026-10862"
BROWSER_DATA = "/automation/browser-data"

with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    url = f"{BASE_URL}/app/timesheet/{TIMESHEET_ID}"

    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)

    print("URL:", page.url)
    print("TITLE:", page.title())
    print("\nTIMESHEET DETAILS:\n")

    print(page.locator("body").inner_text()[:15000])

    context.close()

print("\nRead-only inspection completed.")
