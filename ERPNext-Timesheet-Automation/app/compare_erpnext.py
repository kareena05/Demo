
import json
from datetime import datetime, date, time, timedelta
from pathlib import Path
from collections import defaultdict
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

BASE_URL = "https://erp.naapbooks.com"
BROWSER_DATA = "/automation/browser-data"
EMPLOYEE_ID = "NB-23-0019"
EXCEL_FILE = Path("/automation/data/task.xlsx")
SHEET_NAME = "Sheet5"
PAGE_SIZE = 500


def normalize(value):
    return " ".join(str(value or "").strip().casefold().split())


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                pass
    raise ValueError(f"Invalid date: {value!r}")


def parse_time(value):
    if isinstance(value, datetime):
        return value.time()
    if isinstance(value, time):
        return value
    if isinstance(value, timedelta):
        seconds = int(value.total_seconds()) % 86400
        return (datetime.min + timedelta(seconds=seconds)).time()
    if isinstance(value, str):
        for fmt in ("%H:%M", "%H:%M:%S"):
            try:
                return datetime.strptime(value.strip(), fmt).time()
            except ValueError:
                pass
    raise ValueError(f"Invalid time: {value!r}")


def load_excel_entries():
    if not EXCEL_FILE.exists():
        raise FileNotFoundError(f"Excel file not found: {EXCEL_FILE}")

    workbook = load_workbook(EXCEL_FILE, data_only=True)

    if SHEET_NAME not in workbook.sheetnames:
        raise ValueError(
            f"Worksheet {SHEET_NAME!r} not found. "
            f"Available sheets: {workbook.sheetnames}"
        )

    sheet = workbook[SHEET_NAME]

    headers = {
        normalize(cell.value): index
        for index, cell in enumerate(sheet[1])
        if cell.value is not None
    }

    required = [
        "date", "project", "taskname",
        "description", "from time", "to time"
    ]

    missing = [h for h in required if h not in headers]
    if missing:
        raise ValueError(f"Missing Excel columns: {missing}")

    entries = []
    current_date = None

    for row_number, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True), start=2
    ):
        values = {
            name: row[index] if index < len(row) else None
            for name, index in headers.items()
        }

        if not any(value is not None and str(value).strip()
                   for value in values.values()):
            continue

        try:
            if values.get("date") not in (None, ""):
                current_date = parse_date(values["date"])

            if current_date is None:
                raise ValueError("Date missing and no previous date to carry forward")

            project = str(values.get("project") or "").strip()
            task_name = str(values.get("taskname") or "").strip()
            description = str(values.get("description") or "").strip()

            if not project or not task_name or not description:
                raise ValueError("Project, task name or description missing")

            start = parse_time(values["from time"])
            end = parse_time(values["to time"])

            if end <= start:
                raise ValueError("End time must be after start time")

            entries.append({
                "row": row_number,
                "date": current_date,
                "project": project,
                "task_name": task_name,
                "description": description,
                "from_time": start,
                "to_time": end
            })

        except Exception as exc:
            raise ValueError(f"Excel row {row_number}: {exc}") from exc

    workbook.close()
    return entries


def fetch_all(context, doctype, fields, filters=None):
    records = []
    start = 0

    while True:
        params = {
            "fields": json.dumps(fields),
            "limit_start": start,
            "limit_page_length": PAGE_SIZE,
            "order_by": "name asc"
        }

        if filters:
            params["filters"] = json.dumps(filters)

        response = context.request.get(
            f"{BASE_URL}/api/resource/{doctype}",
            params=params
        )

        
        if response.status == 403:
            raise RuntimeError(
                f"\nERPNext returned HTTP 403 while reading {doctype}.\n"
                "The login check was completed before this request.\n"
                "This usually means the logged-in ERPNext account does not "
                f"have Read permission for the {doctype} DocType, or its "
                "user permissions restrict access.\n\n"
                "Please ask your ERPNext administrator to check the account's "
                f"Read permission and User Permissions for {doctype}.\n"
                "The automation has stopped without creating Timesheets."
            )

        if response.status != 200:
            raise RuntimeError(
                f"{doctype} API failed: HTTP {response.status} "
                f"{response.text()[:1000]}"
            )

        batch = response.json().get("data", [])
        records.extend(batch)

        print(f"Fetched {doctype}: {len(records)} records")

        if len(batch) < PAGE_SIZE:
            break

        start += len(batch)

    return records


def main():
    print("Reading Excel...")
    entries = load_excel_entries()

    if not entries:
        print("No valid Excel entries found.")
        return

    groups = defaultdict(list)

    for entry in entries:
        key = (entry["date"], normalize(entry["project"]))
        groups[key].append(entry)

    print(f"Excel activity rows: {len(entries)}")
    print(f"Timesheet groups: {len(groups)}")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=BROWSER_DATA,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )

        page = context.pages[0] if context.pages else context.new_page()
        page.goto(f"{BASE_URL}/app", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        print("\nFetching ERPNext records...")

        projects = fetch_all(
            context,
            "Project",
            ["name", "project_name", "status", "is_active"]
        )

        tasks = fetch_all(
            context,
            "Task",
            ["name", "subject", "project", "status"]
        )

        timesheets = fetch_all(
            context,
            "Timesheet",
            [
                "name", "employee", "start_date",
                "end_date", "parent_project", "status"
            ],
            filters=[
                ["Timesheet", "employee", "=", EMPLOYEE_ID]
            ]
        )

        context.close()

    project_map = defaultdict(list)
    for project in projects:
        project_map[normalize(project.get("project_name"))].append(project)

    print("\n" + "=" * 75)
    print("READ-ONLY RECONCILIATION REPORT")
    print("=" * 75)

    for (work_date, project_name), activities in sorted(groups.items()):
        print(f"\nDate: {work_date}")
        print(f"Excel Project: {activities[0]['project']}")

        matching_projects = project_map.get(project_name, [])

        if len(matching_projects) != 1:
            print(
                "PROJECT: NOT RESOLVED"
                if not matching_projects
                else "PROJECT: MULTIPLE MATCHES"
            )
            continue

        project = matching_projects[0]
        project_id = project["name"]

        print(f"ERPNext Project: {project_id}")
        print(f"Project Status: {project.get('status')}")

        for activity in activities:
            task_name = normalize(activity["task_name"])

            # Match Task subject containing the Excel task name.
            # Task status is deliberately ignored.
            same_project = [
                task for task in tasks
                if task.get("project") == project_id
                and task_name in normalize(task.get("subject"))
            ]

            print(f"\n  Task: {activity['task_name']}")

            if len(same_project) == 1:
                task = same_project[0]
                print(f"  REUSE: {task['name']}")
                print(f"  Subject: {task['subject']}")
                print(f"  Status (informational only): {task.get('status')}")

            elif len(same_project) > 1:
                print("  MULTIPLE MATCHING TASKS IN THIS PROJECT:")
                for task in same_project:
                    print(f"    {task['name']} - {task['subject']}")
                print("  ACTION: Resolve matching Task before creation.")

            else:
                other_project_matches = [
                    task for task in tasks
                    if task_name in normalize(task.get("subject"))
                ]

                if other_project_matches:
                    print("  MATCH FOUND ONLY IN OTHER PROJECTS:")
                    for task in other_project_matches:
                        print(
                            f"    {task['name']} - "
                            f"{task['subject']} - Project {task.get('project')}"
                        )
                    print("  ACTION: Do not attach an unrelated project's Task.")
                else:
                    print("  ACTION: NEW TASK WOULD BE NEEDED")

        existing = [
            ts for ts in timesheets
            if ts.get("start_date") == work_date.isoformat()
            and ts.get("parent_project") == project_id
        ]

        print("\n  TIMESHEET CHECK:")

        if len(existing) == 1:
            ts = existing[0]
            print(f"  SKIP - Already exists: {ts['name']}")
            print(f"  Status: {ts.get('status')}")
        elif len(existing) > 1:
            print("  REVIEW - Multiple matching Timesheets:")
            for ts in existing:
                print(f"    {ts['name']} - {ts.get('status')}")
        else:
            print("  READY - No existing Timesheet; Draft would be needed.")

        print(f"  Activity rows: {len(activities)}")

    print("\n" + "=" * 75)
    print("RECONCILIATION COMPLETED - NO ERPNext RECORDS MODIFIED")
    print("=" * 75)


if __name__ == "__main__":
    main()
