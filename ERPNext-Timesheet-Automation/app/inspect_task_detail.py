
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
TASK_ID = "TASK-2026-02717"
BROWSER_DATA = "/automation/browser-data"

with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    page.goto(
        f"{BASE_URL}/app/task/{TASK_ID}",
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(5000)

    print("URL:", page.url)
    print("TITLE:", page.title())
    print("\nTASK DETAILS:\n")
    print(page.locator("body").inner_text()[:12000])

    context.close()

print("\nRead-only inspection completed.")
