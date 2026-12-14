
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
BROWSER_DATA = "/automation/browser-data"

PAGES = [
    ("TASK", f"{BASE_URL}/app/task/TASK-2026-02717"),
    ("PROJECT", f"{BASE_URL}/app/project/PROJ-0022"),
]

with sync_playwright() as playwright:
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=BROWSER_DATA,
        headless=True,
        viewport={"width": 1440, "height": 900},
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )

    page = context.pages[0] if context.pages else context.new_page()

    for name, url in PAGES:
        print("\n" + "=" * 70)
        print(name)
        print("=" * 70)

        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(4000)

        print("URL:", page.url)
        print("TITLE:", page.title())

        controls = page.locator(
            "input, textarea, select, [role='combobox']"
        )

        for i in range(controls.count()):
            control = controls.nth(i)

            try:
                if not control.is_visible():
                    continue

                details = control.evaluate("""
                    el => ({
                        tag: el.tagName,
                        type: el.getAttribute('type'),
                        name: el.getAttribute('name'),
                        dataFieldname: el.getAttribute('data-fieldname'),
                        placeholder: el.getAttribute('placeholder'),
                        ariaLabel: el.getAttribute('aria-label'),
                        value: el.value || '',
                        text: el.innerText || ''
                    })
                """)

                print(details)

            except Exception:
                pass

        print("\nPAGE TEXT:")
        print(page.locator("body").inner_text()[:5000])

    context.close()

print("\nRead-only inspection completed.")
