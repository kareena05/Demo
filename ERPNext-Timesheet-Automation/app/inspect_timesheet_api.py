
import json
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
BROWSER_DATA = "/automation/browser-data"

TIMESHEET_ID = "TS-2026-10862"

with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()
    page.goto(f"{BASE_URL}/app", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)

    response = context.request.get(
        f"{BASE_URL}/api/resource/Timesheet/{TIMESHEET_ID}"
    )

    print("TIMESHEET API STATUS:", response.status)
    print(json.dumps(response.json(), indent=2, ensure_ascii=False)[:20000])

    print("\nACTIVITY TYPES")

    response = context.request.get(
        f"{BASE_URL}/api/resource/Activity Type",
        params={
            "fields": json.dumps(["name", "activity_type"]),
            "limit_page_length": 100
        }
    )

    print("ACTIVITY TYPE API STATUS:", response.status)
    print(json.dumps(response.json(), indent=2, ensure_ascii=False)[:10000])

    context.close()

print("\nRead-only inspection completed.")
