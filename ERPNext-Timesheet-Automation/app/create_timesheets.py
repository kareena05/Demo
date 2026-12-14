
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

from compare_erpnext import (
    BASE_URL,
    BROWSER_DATA,
    EMPLOYEE_ID,
    load_excel_entries,
    fetch_all,
)

from prepare_timesheets import (
    ACTIVITY_TYPE,
    COMPANY,
    normalize,
    make_datetime,
    find_task,
    validate_group,
)

LOG_FILE = Path("/automation/logs/timesheet_creation.jsonl")


def log_result(date, project, status, name=None, message=None):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "date": str(date),
        "project": project,
        "status": status,
        "timesheet": name,
        "message": message,
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def is_project_active(value):
    return str(value).strip().casefold() in (
        "1", "true", "yes"
    )


def get_existing_timesheets(context, work_date, project_id):
    filters = [
        ["Timesheet", "employee", "=", EMPLOYEE_ID],
        ["Timesheet", "start_date", "=", work_date.isoformat()],
        ["Timesheet", "parent_project", "=", project_id],
    ]

    response = context.request.get(
        f"{BASE_URL}/api/resource/Timesheet",
        params={
            "fields": json.dumps([
                "name",
                "employee",
                "start_date",
                "parent_project",
                "docstatus",
                "status",
            ]),
            "filters": json.dumps(filters),
            "limit_page_length": 100,
        },
        timeout=60000,
    )

    if not response.ok:
        raise RuntimeError(
            f"Duplicate check failed: HTTP {response.status}"
        )

    return response.json().get("data", [])


def verify_timesheet(context, name, expected):
    response = context.request.get(
        f"{BASE_URL}/api/resource/Timesheet/{name}",
        timeout=60000,
    )

    if not response.ok:
        raise RuntimeError(
            f"Could not verify {name}: HTTP {response.status}"
        )

    document = response.json().get("data", {})

    checks = {
        "docstatus": document.get("docstatus") == 0,
        "employee": document.get("employee") == expected["employee"],
        "date": document.get("start_date") == expected["start_date"],
        "project": document.get("parent_project") == expected["parent_project"],
        "activity_count": len(document.get("time_logs", []))
        == len(expected["time_logs"]),
    }

    failed = [key for key, passed in checks.items() if not passed]

    if failed:
        raise RuntimeError(
            f"Verification failed for {name}: {', '.join(failed)}"
        )

    return document


def get_csrf_token(context, page):
    # First try the token exposed by the logged-in Frappe page.
    token = page.evaluate(
        "() => window.frappe?.csrf_token || null"
    )

    if token:
        return token

    # Fallback: read the CSRF cookie.
    cookies = context.cookies(BASE_URL)

    for cookie in cookies:
        if cookie["name"] == "csrf_token":
            return cookie["value"]

    raise RuntimeError(
        "CSRF token not found. Please check your ERPNext login session."
    )

def build_payloads(context):
    entries = load_excel_entries()

    if not entries:
        raise RuntimeError("No Excel entries found.")

    groups = defaultdict(list)
    
    for entry in entries:
        key = (entry["date"], normalize(entry["project"]))
        groups[key].append(entry)

    projects = fetch_all(
        context,
        "Project",
        ["name", "project_name", "status", "is_active"],
    )

    tasks = fetch_all(
        context,
        "Task",
        ["name", "subject", "project", "status"],
    )

    timesheets = fetch_all(
        context,
        "Timesheet",
        [
            "name", "employee", "start_date",
            "end_date", "parent_project", "status",
        ],
        filters=[
            ["Timesheet", "employee", "=", EMPLOYEE_ID]
        ],
    )

    project_map = defaultdict(list)

    for project in projects:
        project_map[normalize(project.get("project_name"))].append(project)

    proposed = []
    blocked = []

    for (work_date, project_name), activities in sorted(groups.items()):

        errors = validate_group(activities)

        if errors:
            blocked.append({
                "date": str(work_date),
                "errors": errors,
            })
            continue

        matching_projects = project_map.get(project_name, [])

        if len(matching_projects) != 1:
            blocked.append({
                "date": str(work_date),
                "errors": ["Project missing or ambiguous"],
            })
            continue

        project = matching_projects[0]
        project_id = project["name"]

        if not is_project_active(project.get("is_active")):
            blocked.append({
                "date": str(work_date),
                "errors": ["Project is not active"],
            })
            continue

        existing = [
            ts for ts in timesheets
            if ts.get("employee") == EMPLOYEE_ID
            and ts.get("start_date") == work_date.isoformat()
            and ts.get("parent_project") == project_id
        ]

        if existing:
            print(
                f"ALREADY EXISTS: {work_date} | {project_id} | "
                f"{', '.join(ts['name'] for ts in existing)}"
            )
            continue

        time_logs = []
        task_errors = []

        for activity in activities:
            task, action = find_task(
                activity["task_name"],
                project_id,
                tasks,
            )

            if action == "CREATE":
                task_errors.append(
                    f"Task does not exist: {activity['task_name']}"
                )
                continue

            from_dt = make_datetime(
                work_date, activity["from_time"]
            )
            to_dt = make_datetime(
                work_date, activity["to_time"]
            )

            hours = (to_dt - from_dt).total_seconds() / 3600

            time_logs.append({
                "task": task["name"],
                "activity_type": ACTIVITY_TYPE,
                "description": activity["description"],
                "from_time": from_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "to_time": to_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "hours": round(hours, 6),
                "project": project_id,
                "is_billable": 0,
                "completed": 0,
            })

        if task_errors:
            blocked.append({
                "date": str(work_date),
                "errors": task_errors,
            })
            continue

        proposed.append({
            "doctype": "Timesheet",
            "docstatus": 0,
            "company": COMPANY,
            "employee": EMPLOYEE_ID,
            "parent_project": project_id,
            "start_date": work_date.isoformat(),
            "end_date": work_date.isoformat(),
            "time_logs": time_logs,
        })

    return proposed, blocked

def main():
    print("=" * 70)
    print("ERPNext TIMESHEET CREATION")
    print("=" * 70)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=BROWSER_DATA,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )

        try:
            page = context.pages[0] if context.pages else context.new_page()

            page.goto(
                f"{BASE_URL}/app",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            page.wait_for_timeout(2000)

            print("\nPreparing Timesheets from latest Excel data...")

            proposed, blocked = build_payloads(context)

            if blocked:
                print("\nSTOPPED: Validation errors found.")
                print(json.dumps(blocked, indent=2, ensure_ascii=False))
                print("No Timesheets were created.")
                return

            if not proposed:
                print("\nNo new Timesheets to create.")
                return

            print(f"\nTimesheets ready for creation: {len(proposed)}")
            csrf_token = get_csrf_token(context, page)

            headers = {
                "X-Frappe-CSRF-Token": csrf_token
            }
            for payload in proposed:
                work_date = payload["start_date"]
                project_id = payload["parent_project"]

                print(
                    f"\nProcessing {work_date} | {project_id} "
                    f"| {len(payload['time_logs'])} activities"
                )

                # Recheck immediately before insertion.
                existing = get_existing_timesheets(
                    context,
                    datetime.strptime(work_date, "%Y-%m-%d").date(),
                    project_id,
                )

                if existing:
                    names = ", ".join(ts["name"] for ts in existing)

                    print(f"SKIPPED - Already exists: {names}")

                    log_result(
                        work_date,
                        project_id,
                        "skipped_existing",
                        message=names,
                    )
                    continue

                response = context.request.post(
                    f"{BASE_URL}/api/resource/Timesheet",
                    headers=headers,
                    data=payload,
                    timeout=60000,
                )

                if not response.ok:
                    message = (
                        f"HTTP {response.status}: {response.text()}"
                    )

                    print("CREATION FAILED:", message)

                    log_result(
                        work_date,
                        project_id,
                        "failed",
                        message=message,
                    )

                    print("Stopping further creation.")
                    break

                result = response.json().get("data", {})
                timesheet_name = result.get("name")

                if not timesheet_name:
                    message = (
                        "Insert response did not contain a Timesheet ID. "
                        "Check ERPNext before rerunning."
                    )

                    print("WARNING:", message)

                    log_result(
                        work_date,
                        project_id,
                        "created_unverified",
                        message=message,
                    )

                    print("Stopping further creation.")
                    break

                try:
                    verify_timesheet(
                        context,
                        timesheet_name,
                        payload,
                    )

                    print(
                        f"CREATED AND VERIFIED: {timesheet_name} "
                        "| Draft"
                    )

                    log_result(
                        work_date,
                        project_id,
                        "created_verified",
                        name=timesheet_name,
                    )

                except Exception as error:
                    print(
                        f"CREATED BUT VERIFICATION FAILED: "
                        f"{timesheet_name} | {error}"
                    )

                    log_result(
                        work_date,
                        project_id,
                        "created_unverified",
                        name=timesheet_name,
                        message=str(error),
                    )

                    print("Stopping further creation.")
                    break

        finally:
            context.close()

    print("\nCreation process finished.")
    print("Check logs/timesheet_creation.jsonl for results.")


if __name__ == "__main__":
    main()
