
from playwright.sync_api import sync_playwright

BROWSER_DATA = "/automation/browser-data"
BASE_URL = "https://erp.naapbooks.com"

PAGES_TO_INSPECT = [
    ("Tasks", f"{BASE_URL}/app/task"),
    ("Timesheets", f"{BASE_URL}/app/timesheet"),
    ("Projects", f"{BASE_URL}/app/projects"),
]


with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    for name, url in PAGES_TO_INSPECT:
        print("\n" + "=" * 70)
        print(f"INSPECTING: {name}")
        print("=" * 70)

        try:
            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_timeout(5000)

            print("URL:", page.url)
            print("TITLE:", page.title())

            body_text = page.locator("body").inner_text()

            print("\nPAGE CONTENT:")
            print(body_text[:7000])

        except Exception as exc:
            print(f"ERROR inspecting {name}: {exc}")

    context.close()

print("\nRead-only inspection completed.")
