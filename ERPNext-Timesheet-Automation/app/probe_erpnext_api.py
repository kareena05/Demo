
import json
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
BROWSER_DATA = "/automation/browser-data"
EMPLOYEE_ID = "NB-23-0019"


def inspect_response(response, label):
    print("\n" + "=" * 65)
    print(label)
    print("=" * 65)

    print("HTTP Status:", response.status)

    try:
        data = response.json()
        print(json.dumps(data, indent=2, ensure_ascii=False)[:10000])
    except Exception:
        print(response.text()[:5000])


with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    page.goto(
        f"{BASE_URL}/app",
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(3000)

    print("Logged-in URL:", page.url)

    # Test Task retrieval
    task_params = {
        "fields": json.dumps([
            "name",
            "subject",
            "project",
            "status"
        ]),
        "limit_page_length": 5
    }

    task_response = context.request.get(
        f"{BASE_URL}/api/resource/Task",
        params=task_params
    )

    inspect_response(task_response, "TASK API TEST")

    # Test Timesheet retrieval
    timesheet_params = {
        "fields": json.dumps([
            "name",
            "employee",
            "start_date",
            "end_date",
            "parent_project",
            "status"
        ]),
        "filters": json.dumps([
            ["Timesheet", "employee", "=", EMPLOYEE_ID]
        ]),
        "limit_page_length": 5
    }

    timesheet_response = context.request.get(
        f"{BASE_URL}/api/resource/Timesheet",
        params=timesheet_params
    )

    inspect_response(timesheet_response, "TIMESHEET API TEST")

    context.close()

print("\nRead-only API inspection completed.")
