
import json
from collections import defaultdict
from datetime import datetime, timedelta

from playwright.sync_api import sync_playwright

from compare_erpnext import (
    BASE_URL,
    BROWSER_DATA,
    EMPLOYEE_ID,
    load_excel_entries,
    fetch_all,
)

ACTIVITY_TYPE = "Execution"
COMPANY = "Naapbooks Limited"


def normalize(value):
    return " ".join(str(value or "").strip().casefold().split())


def make_datetime(work_date, work_time):
    return datetime.combine(work_date, work_time)


def find_task(task_name, project_id, tasks):
    """
    Ignore Task status.
    Prefer Tasks belonging to the requested Project.
    Prefer exact Subject matches, otherwise use a deterministic
    partial match.
    """
    search_name = normalize(task_name)

    matches = [
        task for task in tasks
        if task.get("project") == project_id
        and search_name in normalize(task.get("subject"))
    ]

    if not matches:
        return None, "CREATE"

    exact_matches = [
        task for task in matches
        if normalize(task.get("subject")) == search_name
    ]

    candidates = exact_matches if exact_matches else matches
    candidates.sort(key=lambda task: task.get("name", ""))

    return candidates[0], "REUSE"


def validate_group(activities):
    errors = []

    ordered = sorted(
        activities,
        key=lambda x: x["from_time"]
    )

    previous_end = None

    for activity in ordered:
        if previous_end and activity["from_time"] < previous_end:
            errors.append(
                f"Overlapping activity near {activity['from_time']}"
            )

        previous_end = activity["to_time"]

    return errors


def main():
    print("Loading Excel entries...")
    entries = load_excel_entries()

    if not entries:
        print("No Excel entries found.")
        return

    groups = defaultdict(list)

    for entry in entries:
        key = (entry["date"], normalize(entry["project"]))
        groups[key].append(entry)

    print(f"Activity rows: {len(entries)}")
    print(f"Timesheet groups: {len(groups)}")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=BROWSER_DATA,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )

        page = context.pages[0] if context.pages else context.new_page()
        page.goto(
            f"{BASE_URL}/app",
            wait_until="domcontentloaded",
            timeout=60000
        )
        page.wait_for_timeout(2000)

        print("\nFetching ERPNext data...")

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

    proposed = []
    blocked = []

    print("\n" + "=" * 75)
    print("TIMESHEET PREVIEW")
    print("=" * 75)

    for (work_date, project_name), activities in sorted(groups.items()):

        print(f"\nDate: {work_date}")
        print(f"Project: {activities[0]['project']}")

        # Validate activity overlaps
        validation_errors = validate_group(activities)

        if validation_errors:
            for error in validation_errors:
                print("BLOCKED:", error)

            blocked.append({
                "date": str(work_date),
                "project": activities[0]["project"],
                "errors": validation_errors
            })
            continue

        # Resolve Project
        matching_projects = project_map.get(project_name, [])

        if len(matching_projects) != 1:
            reason = (
                "Project not found"
                if not matching_projects
                else "Multiple Projects have the same name"
            )

            print("BLOCKED:", reason)

            blocked.append({
                "date": str(work_date),
                "project": activities[0]["project"],
                "errors": [reason]
            })
            continue

        project = matching_projects[0]
        project_id = project["name"]

        if not project.get("is_active"):
            reason = "Project is not active"
            print("BLOCKED:", reason)

            blocked.append({
                "date": str(work_date),
                "project": activities[0]["project"],
                "errors": [reason]
            })
            continue

        # Check existing Timesheets
        existing = [
            ts for ts in timesheets
            if ts.get("employee") == EMPLOYEE_ID
            and ts.get("start_date") == work_date.isoformat()
            and ts.get("parent_project") == project_id
        ]

        if existing:
            print("SKIPPED - Existing Timesheet found:")

            for ts in existing:
                print(
                    f"  {ts['name']} | Status: {ts.get('status')}"
                )

            continue

        # Resolve Tasks and prepare activity rows
        time_logs = []
        task_creation_requests = []

        task_errors = []

        for activity in activities:
            task, action = find_task(
                activity["task_name"],
                project_id,
                tasks
            )

            if action == "CREATE":
                # Same new Task may be referenced by multiple rows.
                task_creation_requests.append({
                    "subject": activity["task_name"],
                    "project": project_id
                })

                print(
                    f"NEW TASK NEEDED: {activity['task_name']}"
                )

                # Do not create the Timesheet until its Task exists.
                task_errors.append(
                    f"Task needs creation: {activity['task_name']}"
                )
                continue

            print(
                f"TASK REUSED: {task['name']} "
                f"| Status: {task.get('status')}"
            )

            from_datetime = make_datetime(
                work_date, activity["from_time"]
            )

            to_datetime = make_datetime(
                work_date, activity["to_time"]
            )

            hours = (
                to_datetime - from_datetime
            ).total_seconds() / 3600

            time_logs.append({
                "task": task["name"],
                "activity_type": ACTIVITY_TYPE,
                "description": activity["description"],
                "from_time": from_datetime.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "to_time": to_datetime.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "hours": round(hours, 6),
                "project": project_id,
                "is_billable": 0,
                "completed": 0
            })

        if task_errors:
            blocked.append({
                "date": str(work_date),
                "project": project_id,
                "errors": task_errors,
                "tasks_to_create": task_creation_requests
            })
            print("BLOCKED - Required Task creation first.")
            continue

        payload = {
            "doctype": "Timesheet",
            "company": COMPANY,
            "employee": EMPLOYEE_ID,
            "parent_project": project_id,
            "start_date": work_date.isoformat(),
            "end_date": work_date.isoformat(),
            "time_logs": time_logs
        }

        proposed.append(payload)

        print(f"READY - {len(time_logs)} activity rows")
        print(
            "Total hours:",
            round(sum(x["hours"] for x in time_logs), 3)
        )

    print("\n" + "=" * 75)
    print("PROPOSED TIMESHEET PAYLOADS")
    print("=" * 75)

    print(json.dumps(
        proposed,
        indent=2,
        ensure_ascii=False
    ))

    print("\n" + "=" * 75)
    print("SUMMARY")
    print("=" * 75)

    print("Draft Timesheets ready:", len(proposed))
    print("Blocked groups:", len(blocked))

    if blocked:
        print("\nBLOCKED GROUP DETAILS:")
        print(json.dumps(blocked, indent=2, ensure_ascii=False))

    print("\nPREVIEW ONLY - NO ERPNext RECORDS MODIFIED.")


if __name__ == "__main__":
    main()
