import datetime
import getpass
import os
import re
import smtplib
from dataclasses import dataclass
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
        lines.append("=" * 50)
        return "\n".join(lines)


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


def save_report(report_text: str, filename: Path) -> Path:
    directory = filename.parent
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
    filename.write_text(report_text + "\n", encoding="utf-8")
    print(f"\n✓ Report saved to {filename}")
    return filename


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
        print(f"{index}. {file_path.name}")

    while True:
        choice = input("Choose a report number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(report_files):
            return report_files[int(choice) - 1]
        print("Please enter a valid number from the list.")


def open_report(filename: Path) -> None:
    if os.name == "nt":
        try:
            os.startfile(str(filename.resolve()))
            print(f"✓ Opened report: {filename}")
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
            print(f"✓ Sent report to the default printer: {filename}")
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
        print(f"✓ Report emailed to {recipient}")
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
    save_report(report_text, save_path)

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


def main():
    chart = BusSeatingChart()
    print("\n" + "=" * 60)
    print("Welcome to the Goldstar Transportation Disciplinary Report Tool")
    print("=" * 60)

    while True:
        print("\nMenu:")
        print("1. Create a new report")
        print("2. Open an existing report")
        print("3. Exit")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            create_report(chart)
        elif choice == "2":
            view_saved_reports()
        elif choice == "3":
            print("Goodbye.")
            break
        else:
            print("Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()
