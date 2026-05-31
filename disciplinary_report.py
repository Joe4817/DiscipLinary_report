import datetime
import getpass
import os
import smtplib
from email.message import EmailMessage

from bus_seating_chart import BusSeatingChart


HEADER_LINES = [
    "Goldstar Transportation",
    "Student Disciplinary Report",
    "=" * 50,
]

DRIVER_NAME = "Joe Rogers"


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


def prompt_time(prompt_text: str) -> str:
    while True:
        value = input(f"{prompt_text} ").strip()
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
    "Not following driver instructions",
    "Fighting with other students",
]


def choose_incident() -> str:
    print("\nSelect the incident type:")
    for index, incident in enumerate(INCIDENT_OPTIONS, start=1):
        print(f"{index}. {incident}")
    print("6. Other")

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


def save_report(report_text: str, filename: str) -> str:
    with open(filename, "w", encoding="utf-8") as report_file:
        report_file.write(report_text + "\n")
    print(f"\n✓ Report saved to {filename}")
    return filename


def print_report(filename: str) -> None:
    if os.name == "nt":
        try:
            abs_path = os.path.abspath(filename)
            os.startfile(abs_path, "print")
            print(f"✓ Sent report to the default printer: {filename}")
        except Exception as e:
            print(f"Error printing report: {e}")
    else:
        print("Automatic printing is only supported on Windows.")
        print(f"Please print the file manually: {os.path.abspath(filename)}")


def send_report_via_email(report_text: str) -> None:
    print("\nEnter email settings to send the report.")
    recipient = prompt_nonempty("Recipient email address: ")
    sender = prompt_nonempty("Sender email address: ")
    smtp_server = prompt_nonempty("SMTP server (for example smtp.gmail.com): ")
    smtp_port = input("SMTP port [587]: ").strip()
    if not smtp_port:
        smtp_port = "587"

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


def choose_student(chart: BusSeatingChart):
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


def format_report(report: dict) -> str:
    lines = HEADER_LINES.copy()
    lines.append(f"Report Date: {report['report_date']}")
    lines.append(f"Date of Incident: {report['incident_date']}")
    lines.append(f"Time of Report: {report['report_time']}")
    lines.append("-")
    lines.append(f"Student Name: {report['student_name']}")
    lines.append(f"Grade: {report['grade']}")
    lines.append(f"Campus/BUS #: {report['bus_number']}")
    lines.append(f"Driver Name: {DRIVER_NAME}")
    lines.append(f"Incident: {report['incident_description']}")
    lines.append("=" * 50)
    return "\n".join(lines)


def main():
    chart = BusSeatingChart()
    print("\n" + "=" * 60)
    print("Welcome to the Goldstar Transportation Disciplinary Report Tool")
    print("=" * 60)

    today_default = datetime.date.today().isoformat()
    report_date = prompt_date("Today\'s date (YYYY-MM-DD):", default=today_default)
    incident_date = prompt_date("Date of the incident (YYYY-MM-DD):")
    report_time = prompt_time("Time of the report (HH:MM, 24-hour):")

    student = choose_student(chart)
    if student:
        student_name = student.name
        grade = student.grade
    else:
        student_name = prompt_nonempty("Student name: ")
        grade = prompt_nonempty("Grade: ")

    bus_number = prompt_nonempty("Campus / Bus #: ")
    incident_description = choose_incident()

    report_data = {
        "report_date": report_date,
        "incident_date": incident_date,
        "report_time": report_time,
        "student_name": student_name,
        "grade": grade,
        "bus_number": bus_number,
        "incident_description": incident_description,
    }

    report_text = format_report(report_data)
    print("\n" + report_text)

    save_path = "student_disciplinary_report.txt"
    save_report(report_text, save_path)

    if prompt_yes_no("Would you like to print this report? (y/n):", default="n"):
        print_report(save_path)

    if prompt_yes_no("Would you like to send this report by email? (y/n):", default="n"):
        send_report_via_email(report_text)


if __name__ == "__main__":
    main()
