import datetime
import getpass
import json
import os
import re
import smtplib
from dataclasses import asdict, dataclass
from email.message import EmailMessage
from pathlib import Path

from bus_seating_chart import BusSeatingChart, Student


HEADER_LINES = [
    "Goldstar Transportation",
    "Student Disciplinary Report",
    "=" * 50,
]

DRIVER_NAME = "Joe Rogers"
REPORT_DIR = Path("reports")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class DisciplinaryReport:
    report_date: str
    incident_date: str
    report_time: str
    student_name: str
    grade: str
    bus_number: str
    incident_description: str
    follow_up_remarks: str = ""
    action_taken: str = ""

    def format_text(self) -> str:
        lines = HEADER_LINES.copy()
        lines.append(f"Report Date: {self.report_date}")
        lines.append(f"Date of Incident: {self.incident_date}")
        lines.append(f"Time of Report: {self.report_time}")
        lines.append("-")
        lines.append(f"Student Name: {self.student_name}")
        lines.append(f"Grade: {self.grade}")
        lines.append(f"Campus/BUS #: {self.bus_number}")
        lines.append(f"Driver Name: {DRIVER_NAME}")
        lines.append(f"Incident: {self.incident_description}")
        if self.follow_up_remarks:
            lines.append(f"Follow-up remarks: {self.follow_up_remarks}")
        if self.action_taken:
            lines.append(f"Action taken: {self.action_taken}")
        lines.append("=" * 50)
        return "\n".join(lines)

    def as_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "DisciplinaryReport":
        return cls(
            report_date=data.get("report_date", ""),
            incident_date=data.get("incident_date", ""),
            report_time=data.get("report_time", ""),
            student_name=data.get("student_name", ""),
            grade=data.get("grade", ""),
            bus_number=data.get("bus_number", ""),
            incident_description=data.get("incident_description", ""),
            follow_up_remarks=data.get("follow_up_remarks", ""),
            action_taken=data.get("action_taken", ""),
        )


def prompt_nonempty(prompt_text: str) -> str:
    while True:
        value = input(prompt_text).strip()
        if value:
            return value
        print("Please enter a value.")


def prompt_date(prompt_text: str, default: str | None = None) -> str:
    while True:
        prompt = f"{prompt_text}"
        if default:
            prompt += f" [{default}] "
        else:
            prompt += " "
        value = input(prompt).strip()
        if not value and default:
            return default
        try:
            parsed = datetime.datetime.strptime(value, "%Y-%m-%d")
            return parsed.date().isoformat()
        except ValueError:
            print("Please enter a date in YYYY-MM-DD format.")


def prompt_time(prompt_text: str, default: str | None = None) -> str:
    while True:
        prompt = prompt_text
        if default:
            prompt += f" [{default}] "
        else:
            prompt += " "

        value = input(prompt).strip()
        if not value and default:
            return default
        if not value:
            print("Please enter a time.")
            continue
        try:
            parsed = datetime.datetime.strptime(value, "%H:%M")
            return parsed.time().strftime("%H:%M")
        except ValueError:
            print("Please enter a time in 24-hour HH:MM format.")


INCIDENT_OPTIONS = [
    "Food and drinks on the bus",
    "Use of profanity",
    "Not seated in assigned seat / running / jumping over seats",
    "Standing while the bus is in motion",
    "Not following driver instructions",
    "Fighting with other students",
    "Bullying or intimidation",
    "Disrespect toward driver or staff",
    "Vandalism or property damage",
    "Throwing objects inside the bus",
    "School dress code not being followed",
    "Video Pull Request",
]


def choose_incident() -> str:
    print("\nSelect the incident type:")
    for index, incident in enumerate(INCIDENT_OPTIONS, start=1):
        print(f"{index}. {incident}")
    print(f"{len(INCIDENT_OPTIONS) + 1}. Other")

    while True:
        choice = input("Incident number: ").strip()
        if not choice.isdigit():
            print("Please enter a number from the list.")
            continue

        choice_num = int(choice)
        if 1 <= choice_num <= len(INCIDENT_OPTIONS):
            return INCIDENT_OPTIONS[choice_num - 1]
        if choice_num == len(INCIDENT_OPTIONS) + 1:
            return prompt_nonempty("Enter a brief incident description: ")

        print("Please enter a valid number from the list.")


ACTION_TAKEN_OPTIONS = [
    "Phone call to parent/guardian",
    "Verbal warning",
    "5-day suspension from bus",
    "10-day suspension from bus",
    "20-day suspension from bus",
    "30-day suspension from bus",
    "Permanent suspension from bus",
    "Other (enter description)",
]


def choose_action_taken() -> str:
    print("\nSelect the action taken:")
    for index, action in enumerate(ACTION_TAKEN_OPTIONS, start=1):
        print(f"{index}. {action}")

    while True:
        choice = input("Action number: ").strip()
        if not choice.isdigit():
            print("Please enter a number from the list.")
            continue
        num = int(choice)
        if 1 <= num <= len(ACTION_TAKEN_OPTIONS):
            selected = ACTION_TAKEN_OPTIONS[num - 1]
            if selected.startswith("Other"):
                return prompt_nonempty("Enter a brief action description: ")
            return selected
        print("Please enter a valid number from the list.")


def prompt_yes_no(prompt_text: str, default: str | None = None) -> bool:
    while True:
        prompt = prompt_text
        if default:
            prompt = f"{prompt_text} [{default}] "
        value = input(prompt).strip().lower()
        if not value and default is not None:
            value = default.lower()
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        print("Please enter 'y' or 'n'.")


def validate_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email))


def prompt_email(prompt_text: str) -> str:
    while True:
        email = input(prompt_text).strip()
        if validate_email(email):
            return email
        print("Please enter a valid email address.")


def report_json_path(filename: Path) -> Path:
    return filename.with_suffix(".json")


def save_report(report: DisciplinaryReport, filename: Path) -> Path:
    directory = filename.parent
    if directory:
        directory.mkdir(parents=True, exist_ok=True)

    report_text = report.format_text()
    filename.write_text(report_text + "\n", encoding="utf-8")
    json_path = report_json_path(filename)
    json_path.write_text(json.dumps(report.as_dict(), indent=2), encoding="utf-8")
    print(f"\nReport saved to {filename}")
    return filename


def parse_report_text(content: str) -> DisciplinaryReport | None:
    fields = {
        "report_date": "",
        "incident_date": "",
        "report_time": "",
        "student_name": "",
        "grade": "",
        "bus_number": "",
        "incident_description": "",
        "follow_up_remarks": "",
        "action_taken": "",
    }

    for line in content.splitlines():
        if line.startswith("Report Date:"):
            fields["report_date"] = line.partition(":")[2].strip()
        elif line.startswith("Date of Incident:"):
            fields["incident_date"] = line.partition(":")[2].strip()
        elif line.startswith("Time of Report:"):
            fields["report_time"] = line.partition(":")[2].strip()
        elif line.startswith("Student Name:"):
            fields["student_name"] = line.partition(":")[2].strip()
        elif line.startswith("Grade:"):
            fields["grade"] = line.partition(":")[2].strip()
        elif line.startswith("Campus/BUS #:"):
            fields["bus_number"] = line.partition(":")[2].strip()
        elif line.startswith("Incident:"):
            fields["incident_description"] = line.partition(":")[2].strip()
        elif line.startswith("Follow-up remarks:"):
            fields["follow_up_remarks"] = line.partition(":")[2].strip()
        elif line.startswith("Action taken:"):
            fields["action_taken"] = line.partition(":")[2].strip()

    if not fields["report_date"] or not fields["incident_date"] or not fields["student_name"]:
        return None
    return DisciplinaryReport.from_dict(fields)


def load_report(filename: Path) -> DisciplinaryReport | None:
    json_path = report_json_path(filename)
    if json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
            return DisciplinaryReport.from_dict(data)
        except Exception:
            pass
    try:
        content = filename.read_text(encoding="utf-8")
        return parse_report_text(content)
    except Exception:
        return None


def migrate_saved_reports() -> int:
    report_files = get_saved_report_files()
    migrated = 0
    for txt_path in report_files:
        json_path = report_json_path(txt_path)
        report = load_report(txt_path)
        if report is None:
            print(f"Warning: Unable to parse report {txt_path.name}; skipping JSON migration.")
            continue

        if json_path.exists():
            try:
                json.loads(json_path.read_text(encoding="utf-8"))
                continue
            except Exception:
                pass

        try:
            json_path.write_text(json.dumps(report.as_dict(), indent=2), encoding="utf-8")
            migrated += 1
        except Exception as e:
            print(f"Warning: Failed to write JSON for {txt_path.name}: {e}")

    return migrated


def get_saved_report_files() -> list[Path]:
    if not REPORT_DIR.is_dir():
        return []
    report_files = [
        path for path in REPORT_DIR.glob("*.txt")
    ]
    return sorted(report_files, key=lambda path: path.stat().st_mtime, reverse=True)


def choose_saved_report_file() -> Path | None:
    report_files = get_saved_report_files()
    if not report_files:
        print("\nNo saved reports found.")
        return None

    print("\nSaved reports:")
    for index, file_path in enumerate(report_files, start=1):
        action_summary = "(action not set)"
        report = load_report(file_path)
        if report is None:
            action_summary = "(error reading action)"
        else:
            action_summary = report.action_taken or "(action not set)"
        print(f"{index}. {file_path.name} - {action_summary}")

    while True:
        choice = input("Choose a report number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(report_files):
            return report_files[int(choice) - 1]
        print("Please enter a valid number from the list.")


def open_report(filename: Path) -> None:
    if os.name == "nt":
        try:
            os.startfile(str(filename.resolve()))
            print(f"Opened report: {filename}")
        except Exception as e:
            print(f"Error opening report: {e}")
    else:
        print("Automatic opening is only supported on Windows.")
        print(f"Please open the file manually: {filename.resolve()}")


def print_report(filename: Path) -> None:
    if os.name == "nt":
        try:
            abs_path = filename.resolve()
            os.startfile(str(abs_path), "print")
            print(f"Sent report to the default printer: {filename}")
        except Exception as e:
            print(f"Error printing report: {e}")
    else:
        print("Automatic printing is only supported on Windows.")
        print(f"Please print the file manually: {filename.resolve()}")


def send_report_via_email(report_text: str) -> None:
    print("\nEnter email settings to send the report.")
    recipient = prompt_email("Recipient email address: ")
    sender = prompt_email("Sender email address: ")
    smtp_server = prompt_nonempty("SMTP server (for example smtp.gmail.com): ")
    smtp_port = input("SMTP port [587]: ").strip() or "587"

    use_tls = prompt_yes_no("Use TLS/STARTTLS? (y/n):", default="y")
    username = input("SMTP username (leave blank to use sender address): ").strip() or sender
    password = getpass.getpass("SMTP password: ")

    message = EmailMessage()
    message["Subject"] = f"Disciplinary Report: {sender} -> {recipient}"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(report_text)

    try:
        smtp_port_value = int(smtp_port)
    except ValueError:
        print("Invalid SMTP port. Email not sent.")
        return

    try:
        if smtp_port_value == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port_value, timeout=30)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port_value, timeout=30)
        with server:
            if use_tls and smtp_port_value != 465:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(message)
        print(f"Report emailed to {recipient}")
    except Exception as e:
        print(f"Error sending email: {e}")


def choose_student(chart: BusSeatingChart) -> Student | None:
    if not chart.students:
        print("No student data is available in the seating chart.")
        return None

    print("\nSearch for a student by name, grade, or seat (for example, '3a', '5b', 'Mia').")
    search_term = prompt_nonempty("Search term: ")
    results = chart.search_student(search_term)

    if not results:
        print("No students matched that search.")
        return None

    if len(results) == 1:
        student = results[0]
        print(f"Found: {student.name} (Grade {student.grade}, Seat {student.seat})")
        return student

    print("Multiple students found:")
    for index, student in enumerate(results, start=1):
        print(f"{index}. {student.name} (Grade {student.grade}, Seat {student.seat})")

    while True:
        choice = input("Choose a student number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(results):
            return results[int(choice) - 1]
        print("Please enter a valid number from the list.")


def make_report_filename(student_name: str, incident_date: str, report_time: str) -> Path:
    safe_student_name = "".join(
        c if c.isalnum() or c in (" ", "_", "-") else "_"
        for c in student_name
    ).strip().replace(" ", "_")
    if not safe_student_name:
        safe_student_name = "student"
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    file_name = (
        f"{safe_student_name}_disciplinary_report_{incident_date}_"
        f"{report_time.replace(':', '')}_{timestamp}.txt"
    )
    return REPORT_DIR / file_name


def create_report(chart: BusSeatingChart) -> None:
    today_default = datetime.date.today().isoformat()
    report_date = prompt_date("Today's date (YYYY-MM-DD):", default=today_default)
    incident_date = prompt_date("Date of the incident (YYYY-MM-DD):")
    report_time = prompt_time(
        "Time of the report (HH:MM, 24-hour):",
        default=datetime.datetime.now().strftime("%H:%M"),
    )

    student = choose_student(chart)
    if student:
        student_name = student.name
        grade = student.grade
    else:
        student_name = prompt_nonempty("Student name: ")
        grade = prompt_nonempty("Grade: ")

    bus_number = prompt_nonempty("Campus / Bus #: ")
    incident_description = choose_incident()
    follow_up_remarks = input("Follow-up remarks (optional): ").strip()

    report = DisciplinaryReport(
        report_date=report_date,
        incident_date=incident_date,
        report_time=report_time,
        student_name=student_name,
        grade=grade,
        bus_number=bus_number,
        incident_description=incident_description,
        follow_up_remarks=follow_up_remarks,
    )

    report_text = report.format_text()
    print("\n" + report_text)

    save_path = make_report_filename(student_name, incident_date, report_time)
    save_report(report, save_path)

    if prompt_yes_no("Would you like to print this report? (y/n):", default="n"):
        print_report(save_path)

    if prompt_yes_no("Would you like to send this report by email? (y/n):", default="n"):
        send_report_via_email(report_text)


def view_saved_reports() -> None:
    report_path = choose_saved_report_file()
    if not report_path:
        return
    if prompt_yes_no("Open the selected report with the default viewer? (y/n):", default="y"):
        open_report(report_path)
    else:
        try:
            with report_path.open("r", encoding="utf-8") as report_file:
                print("\n" + report_file.read())
        except Exception as e:
            print(f"Error reading report: {e}")


def summarize_saved_reports() -> None:
    report_files = get_saved_report_files()
    if not report_files:
        print("\nNo saved reports found.")
        return

    print("\nSaved report summary:")
    print("Index | File name | Student | Incident date | Action taken")
    print("----- | --------- | ------- | ------------- | ------------")
    for index, file_path in enumerate(report_files, start=1):
        report = load_report(file_path)
        if report is None:
            summary = "(error reading)"
            student = "?"
            incident_date = "?"
            action_taken = "?"
        else:
            summary = None
            student = report.student_name
            incident_date = report.incident_date
            action_taken = report.action_taken or "(not set)"
        print(f"{index}. {file_path.name} | {student} | {incident_date} | {action_taken}")


def update_action_on_saved_report() -> None:
    report_path = choose_saved_report_file()
    if not report_path:
        return
    report = load_report(report_path)
    if report is None:
        print("Error reading report.")
        return

    print("\nCurrent report contents:\n")
    print(report.format_text())

    if not prompt_yes_no("Would you like to set/update the action taken for this report? (y/n):", default="y"):
        return

    report.action_taken = choose_action_taken()

    try:
        save_report(report, report_path)
        print(f"\nUpdated action taken in {report_path}")
        if prompt_yes_no("Would you like to view the updated report now? (y/n):", default="y"):
            print("\n" + report.format_text())
    except Exception as e:
        print(f"Error saving updated report: {e}")


def run_regression_test() -> None:
    test_report_path = REPORT_DIR / "__test_disciplinary_report.txt"
    test_json_path = report_json_path(test_report_path)
    for path in (test_report_path, test_json_path):
        if path.exists():
            path.unlink()

    report = DisciplinaryReport(
        report_date="2026-06-10",
        incident_date="2026-06-09",
        report_time="08:30",
        student_name="Test Student",
        grade="6",
        bus_number="2B",
        incident_description="Test incident",
        follow_up_remarks="Follow-up note",
        action_taken="Phone call to parent/guardian",
    )

    save_report(report, test_report_path)
    loaded = load_report(test_report_path)
    if loaded is None:
        print("Regression test failed: could not load saved report.")
        return
    if loaded.student_name != report.student_name:
        print("Regression test failed: student name mismatch.")
        return
    if loaded.action_taken != report.action_taken:
        print("Regression test failed: action_taken mismatch.")
        return

    loaded.action_taken = "10-day suspension from bus"
    save_report(loaded, test_report_path)

    updated = load_report(test_report_path)
    if updated is None or updated.action_taken != "10-day suspension from bus":
        print("Regression test failed: updated action_taken was not saved.")
        return

    for path in (test_report_path, test_json_path):
        if path.exists():
            path.unlink()

    print("Regression test passed.")


def run_seating_chart_menu(chart: BusSeatingChart) -> None:
    while True:
        print("\n" + "=" * 60)
        print("SCHOOL BUS SEATING CHART MANAGER")
        print("=" * 60)
        print("1. Add a student")
        print("2. View seating chart")
        print("3. Preview and print seating chart")
        print("4. Export seating chart to file")
        print("5. Search for student")
        print("6. List all students")
        print("7. View students by grade")
        print("8. Remove a student")
        print("9. Save and return to main menu")

        choice = input("Enter your choice (1-9): ").strip()
        if choice == '1':
            print("\n--- Add Student ---")
            name = input("Enter student name: ").strip()
            grade = input("Enter grade (e.g., K, 1, 2, 3...): ").strip()
            seat = input("Enter seat (e.g., 1a for Row 1 Male, 1b for Row 1 Female): ").strip()
            chart.add_student(name, grade, seat)
        elif choice == '2':
            chart.view_seating_chart()
        elif choice == '3':
            print("\n--- Preview and Print Seating Chart ---")
            chart.view_seating_chart()
            if prompt_yes_no("Print this seating chart? (y/n):", default="n"):
                filename = input("Enter print filename [seating_chart.txt]: ").strip() or "seating_chart.txt"
                chart.print_seating_chart(filename)
        elif choice == '4':
            print("\n--- Export Seating Chart ---")
            filename = input("Enter export filename [seating_chart.txt]: ").strip() or "seating_chart.txt"
            chart.export_seating_chart(filename)
        elif choice == '5':
            print("\n--- Search Student ---")
            search_term = input("Enter name, grade, or seat to search: ").strip()
            results = chart.search_student(search_term)
            if results:
                print(f"\nFound {len(results)} result(s):")
                for result in results:
                    print(f"  - {result}")
            else:
                print(f"No students found matching '{search_term}'")
        elif choice == '6':
            chart.list_all_students()
        elif choice == '7':
            print("\n--- Students by Grade ---")
            grade = input("Enter grade to view: ").strip()
            students = chart.get_students_by_grade(grade)
            if students:
                print(f"\nGrade {grade} has {len(students)} student(s):")
                for student in students:
                    print(f"  - {student}")
            else:
                print(f"No students found in grade {grade}")
        elif choice == '8':
            print("\n--- Remove Student ---")
            seat = input("Enter seat number to remove (e.g., 1a): ").strip()
            chart.remove_student(seat)
        elif choice == '9':
            chart.save_to_file()
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 9.")


def run_report_menu(chart: BusSeatingChart) -> None:
    while True:
        print("\nMenu:")
        print("1. Create a new report")
        print("2. Open an existing report")
        print("3. Update action taken on a saved report")
        print("4. Show report summary")
        print("5. Return to main menu")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            create_report(chart)
        elif choice == "2":
            view_saved_reports()
        elif choice == "3":
            update_action_on_saved_report()
        elif choice == "4":
            summarize_saved_reports()
        elif choice == "5":
            break
        else:
            print("Please enter 1, 2, 3, 4, or 5.")


def main() -> None:
    chart = BusSeatingChart()
    migrated = migrate_saved_reports()
    if migrated:
        print(f"\nMigrated {migrated} saved report(s) to structured JSON.")

    print("\n" + "=" * 60)
    print("Welcome to the Goldstar Transportation Transportation Tool")
    print("=" * 60)

    while True:
        print("\nMain Menu:")
        print("1. Bus seating chart manager")
        print("2. Disciplinary report tool")
        print("3. Run regression test")
        print("4. Save and exit")
        print("5. Exit without saving")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            run_seating_chart_menu(chart)
        elif choice == "2":
            run_report_menu(chart)
        elif choice == "3":
            run_regression_test()
        elif choice == "4":
            chart.save_to_file()
            print("Goodbye.")
            break
        elif choice == "5":
            if prompt_yes_no("Are you sure you want to exit without saving? (y/n):", default="n"):
                print("Goodbye.")
                break
        else:
            print("Please enter 1, 2, 3, 4, or 5.")


if __name__ == "__main__":
    main()
