
from pathlib import Path
from datetime import datetime, date, time
from collections import defaultdict
from openpyxl import load_workbook

DATA_DIR = Path("/automation/data")

REQUIRED_COLUMNS = [
    "date", "day", "project", "taskname",
    "description", "from time", "to time"
]


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return datetime.strptime(value.strip(), "%d-%m-%Y").date()

    raise ValueError(f"Invalid date: {value}")


def parse_time(value):
    if isinstance(value, datetime):
        return value.time()

    if isinstance(value, time):
        return value

    if isinstance(value, str):
        return datetime.strptime(value.strip(), "%H:%M").time()

    raise ValueError(f"Invalid time: {value}")


def find_excel_file():
    files = list(DATA_DIR.glob("*.xlsx"))

    if not files:
        raise FileNotFoundError(
            "No .xlsx file found in the data folder."
        )

    if len(files) > 1:
        raise ValueError(
            "Multiple Excel files found. Keep only the workbook "
            "you want to process in the data folder."
        )

    return files[0]


def main():
    excel_file = find_excel_file()

    print("=" * 65)
    print("ERPNext TIMESHEET - EXCEL VALIDATION")
    print("=" * 65)
    print(f"File: {excel_file.name}")

    workbook = load_workbook(excel_file, data_only=True)
    sheet = workbook["Sheet5"]

    headers = {
        str(cell.value).strip().lower(): index
        for index, cell in enumerate(sheet[1])
        if cell.value is not None
    }

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in headers
    ]

    if missing_columns:
        raise ValueError(
            f"Missing Excel columns: {', '.join(missing_columns)}"
        )

    def get_value(row, column):
        return row[headers[column]]

    grouped = defaultdict(list)
    errors = []
    warnings = []
    previous_date = None

    for row_number, row in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2
    ):
        values = [value for value in row]

        # Ignore completely blank rows.
        if all(value is None or str(value).strip() == "" for value in values):
            continue

        raw_date = get_value(row, "date")
        raw_from = get_value(row, "from time")
        raw_to = get_value(row, "to time")

        # Carry forward the previous date for continuation rows.
        try:
            if raw_date is not None and str(raw_date).strip():
                current_date = parse_date(raw_date)
                previous_date = current_date
            else:
                current_date = previous_date

            if current_date is None:
                raise ValueError("Date is missing.")

        except Exception as exc:
            errors.append(f"Row {row_number}: {exc}")
            continue

        # Ignore separator rows without time entries.
        if raw_from is None and raw_to is None:
            continue

        project = get_value(row, "project")
        task_name = get_value(row, "taskname")
        description = get_value(row, "description")
        day_name = get_value(row, "day")

        row_errors = []

        if not project or not str(project).strip():
            row_errors.append("Project is missing.")

        if not task_name or not str(task_name).strip():
            row_errors.append("Task name is missing.")

        if not description or not str(description).strip():
            row_errors.append("Description is missing.")

        try:
            start_time = parse_time(raw_from)
        except Exception:
            start_time = None
            row_errors.append("Invalid or missing From Time.")

        try:
            end_time = parse_time(raw_to)
        except Exception:
            end_time = None
            row_errors.append("Invalid or missing To Time.")

        if start_time and end_time and end_time <= start_time:
            row_errors.append("End time must be later than start time.")

        if row_errors:
            for error in row_errors:
                errors.append(f"Row {row_number}: {error}")
            continue

        actual_day = current_date.strftime("%A")

        if day_name and str(day_name).strip().lower() != actual_day.lower():
            warnings.append(
                f"Row {row_number}: Date {current_date:%d-%m-%Y} "
                f"is {actual_day}, but Excel says {day_name}."
            )

        start_minutes = start_time.hour * 60 + start_time.minute
        end_minutes = end_time.hour * 60 + end_time.minute

        activity = {
            "row": row_number,
            "task": str(task_name).strip(),
            "description": str(description).strip(),
            "start": start_time,
            "end": end_time,
            "duration": end_minutes - start_minutes,
            "start_minutes": start_minutes,
            "end_minutes": end_minutes
        }

        key = (current_date, str(project).strip())
        grouped[key].append(activity)

    # Check overlapping activities within each Timesheet.
    for (entry_date, project), activities in grouped.items():
        sorted_activities = sorted(
            activities,
            key=lambda item: item["start_minutes"]
        )

        for previous, current in zip(
            sorted_activities,
            sorted_activities[1:]
        ):
            if current["start_minutes"] < previous["end_minutes"]:
                errors.append(
                    f"Rows {previous['row']} and {current['row']}: "
                    f"Overlapping activities on "
                    f"{entry_date:%d-%m-%Y} ({project})."
                )

    print("\n" + "=" * 65)
    print("GROUPED TIMESHEET PREVIEW")
    print("=" * 65)

    total_activities = 0
    total_minutes = 0

    for (entry_date, project), activities in sorted(grouped.items()):
        group_minutes = sum(item["duration"] for item in activities)
        total_activities += len(activities)
        total_minutes += group_minutes

        print(f"\nDate: {entry_date:%d-%m-%Y}")
        print(f"Project: {project}")
        print(f"Activities: {len(activities)}")

        for item in activities:
            hours, minutes = divmod(item["duration"], 60)

            print(
                f"  {item['start']:%H:%M} - {item['end']:%H:%M}"
                f" | {hours}h {minutes}m"
            )
            print(f"  Task: {item['task']}")
            print(f"  Description: {item['description']}")

        hours, minutes = divmod(group_minutes, 60)
        print(f"  Timesheet total: {hours}h {minutes}m")

    print("\n" + "=" * 65)
    print("VALIDATION RESULTS")
    print("=" * 65)

    print(f"Timesheets identified: {len(grouped)}")
    print(f"Activities identified: {total_activities}")

    hours, minutes = divmod(total_minutes, 60)
    print(f"Total recorded time: {hours}h {minutes}m")

    if warnings:
        print("\nWARNINGS:")
        for warning in warnings:
            print("WARNING:", warning)

    if errors:
        print("\nERRORS:")
        for error in errors:
            print("ERROR:", error)

        print("\nPlease correct the errors before proceeding.")
    else:
        print("\nNo validation errors found.")
        print("This is a preview only. Nothing was created in ERPNext.")

    workbook.close()


if __name__ == "__main__":
    main()
