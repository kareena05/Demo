
from playwright.sync_api import sync_playwright

BROWSER_DATA = "/automation/browser-data"
ERP_URL = "https://erp.naapbooks.com"
SHAREPOINT_URL = (
    "https://naapbooks-my.sharepoint.com/:x:/r/personal/"
    "karina_b_naapbooks_com/_layouts/15/Doc.aspx?"
    "sourcedoc=%7B046D25F5-5445-487F-99D9-AB71FF20C2E9%7D"
    "&file=task.xlsx&action=default&mobileredirect=true&DefaultItemOpen=1"
)


def get_logged_user(context):
    try:
        response = context.request.get(
            f"{ERP_URL}/api/method/frappe.auth.get_logged_user",
            timeout=20000
        )

        if response.status != 200:
            return None

        data = response.json()
        return data.get("message")

    except Exception:
        return None


def is_login_page(url):
    url = url.lower()
    return (
        "login.microsoftonline.com" in url
        or "login.live.com" in url
        or "/login" in url
        or "authenticate.aspx" in url
    )


def wait_for_manual_login(page, message):
    print("\n" + "=" * 60)
    print(message)
    print("Complete the login in the browser window.")
    print("After login is successful, return to this terminal.")
    print("Press ENTER to continue.")
    print("=" * 60)

    input()

    page.wait_for_load_state("domcontentloaded", timeout=30000)


def ensure_erpnext_login(context, page):
    user = get_logged_user(context)

    if user and user.lower() != "guest":
        print(f"ERPNext session is valid. Logged in as: {user}")
        return user

    print("\nERPNext login is missing or expired.")
    page.goto(f"{ERP_URL}/login", wait_until="domcontentloaded")

    wait_for_manual_login(
        page,
        "ERPNext requires you to log in."
    )

    user = get_logged_user(context)

    if not user or user.lower() == "guest":
        raise RuntimeError(
            "ERPNext login was not verified. "
            "Please check the login and run the workflow again."
        )

    print(f"ERPNext login verified. Logged in as: {user}")
    return user


def ensure_sharepoint_login(page):
    print("\nChecking SharePoint session...")

    page.goto(
        SHAREPOINT_URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    if is_login_page(page.url):
        wait_for_manual_login(
            page,
            "SharePoint login is missing or expired."
        )

        if is_login_page(page.url):
            raise RuntimeError(
                "SharePoint login was not completed. "
                "Please sign in and run the workflow again."
            )

    print("SharePoint page opened. Current URL:", page.url)


def main():
    print("\nChecking saved browser sessions...")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=BROWSER_DATA,
            headless=False,
            viewport={"width": 1440, "height": 900},
            accept_downloads=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        try:
            page = context.pages[0] if context.pages else context.new_page()

            ensure_erpnext_login(context, page)
            ensure_sharepoint_login(page)

            print("\nBoth session checks completed.")

        finally:
            context.close()


if __name__ == "__main__":
    main()
