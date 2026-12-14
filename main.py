import csv
import json
from datetime import datetime

DATA_FILE = "students.json"
STUDENTS_CSV = "students.csv"
ATTENDANCE_CSV = "attendance.csv"
NEW_STUDENTS_CSV = "new_students.csv"
NEW_GRADES_CSV = "new_grades.csv"
NEW_ATTENDANCE_CSV = "new_attendance.csv"
IMPORTED_STUDENTS_CSV = "imported_students.csv"
PASS_MARK = 50


def valid_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def parse_attendance_date(date_str):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            students = data.get("students", {})
            grades = data.get("grades", {})
            attendance = data.get("attendance", {})
            last_student_id = data.get("last_student_id", 1000)
            if students:
                highest_student_id = max(int(student_id) for student_id in students)
                last_student_id = max(last_student_id, highest_student_id)
            return students, grades, attendance, last_student_id
    except (FileNotFoundError, json.JSONDecodeError):
        return {}, {}, {}, 1000


def save_data(students, grades, attendance, last_student_id):
    data = {
        "students": students,
        "grades": grades,
        "attendance": attendance,
        "last_student_id": last_student_id
    }
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def generate_student_id(last_student_id):
    last_student_id += 1
    return str(last_student_id), last_student_id


def find_student_exact(students, name):
    target = name.strip().lower()
    return next(
        (student_id for student_id, student_name in students.items() if student_name.lower() == target),
        None
    )


def find_student_by_id(students, student_id):
    student_id = student_id.strip()
    return student_id if student_id in students else None


def get_student_or_notify(students, prompt="Enter student ID: "):
    student_id = find_student_by_id(students, input(prompt))
    if student_id is None:
        print("Student ID not found!")
        return None
    return student_id


def prompt_grade(prompt="Enter student grade: "):
    try:
        grade = float(input(prompt))
    except ValueError:
        print("Please enter a valid number!")
        return None
    if not (0 <= grade <= 100):
        print("Invalid grade! Enter a grade between 0 and 100.")
        return None
    return grade


def prompt_date(prompt="Enter date: "):
    date = parse_attendance_date(input(prompt).strip())
    if date is None:
        print("Invalid date! Use YYYY-MM-DD or DD-MM-YYYY.")
        return None
    return date


def prompt_attendance_status(prompt="Enter status (Present/Absent): "):
    status = input(prompt).strip().capitalize()
    if status not in ("Present", "Absent"):
        print("Invalid attendance status.")
        return None
    return status


def calculate_attendance_stats(records):
    total_days = len(records)
    present_days = sum(1 for status in records.values() if status == "Present")
    absent_days = sum(1 for status in records.values() if status == "Absent")
    percentage = (present_days / total_days) * 100 if total_days > 0 else None
    return total_days, present_days, absent_days, percentage


def export_to_csv(students, grades):
    with open(STUDENTS_CSV, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Student ID", "Name", "Grade"])
        for student_id, name in students.items():
            writer.writerow([student_id, name, grades.get(student_id, "No grade")])
    print("Data exported successfully!")


def export_attendance_to_csv(students, attendance):
    with open(ATTENDANCE_CSV, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Student ID", "Student Name", "Date", "Status"])
        for student_id, records in attendance.items():
            student_name = students.get(student_id, "Unknown")
            for date_str, status in records.items():
                normalized_date = parse_attendance_date(date_str) or date_str
                writer.writerow([student_id, student_name, normalized_date, status])
    print("Attendance exported successfully!")


def import_students_from_csv(state):
    students = state["students"]
    try:
        with open(NEW_STUDENTS_CSV, "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            next(reader, None)
            imported_rows = []
            skipped_rows = 0
            for row in reader:
                if not row or not row[0].strip():
                    skipped_rows += 1
                    continue
                name = row[0].strip()
                student_id, state["last_student_id"] = generate_student_id(state["last_student_id"])
                students[student_id] = name
                imported_rows.append([name])
        if imported_rows:
            save_data(students, state["grades"], state["attendance"], state["last_student_id"])
            with open(IMPORTED_STUDENTS_CSV, "a", newline="", encoding="utf-8") as archive:
                writer = csv.writer(archive)
                writer.writerows(imported_rows)
            with open(NEW_STUDENTS_CSV, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Name"])
            print(f"Students imported successfully! ({len(imported_rows)} added, {skipped_rows} skipped)")
        else:
            print("No new students to import!")
    except FileNotFoundError:
        print("CSV file not found!")
    except OSError as error:
        print("File error:", error)


def import_grades_from_csv(state):
    students = state["students"]
    grades = state["grades"]
    try:
        with open(NEW_GRADES_CSV, "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            next(reader, None)
            updated_count = 0
            skipped_count = 0
            for row in reader:
                if len(row) < 2:
                    skipped_count += 1
                    continue
                student_id = find_student_by_id(students, row[0])
                if student_id is None:
                    skipped_count += 1
                    continue
                try:
                    grade = float(row[1].strip())
                except ValueError:
                    skipped_count += 1
                    continue
                if 0 <= grade <= 100:
                    grades[student_id] = grade
                    updated_count += 1
                else:
                    skipped_count += 1
            if updated_count > 0:
                save_data(students, grades, state["attendance"], state["last_student_id"])
                print(f"Grades imported successfully! ({updated_count} updated, {skipped_count} skipped)")
            else:
                print(f"No grades were imported! ({skipped_count} skipped)")
    except FileNotFoundError:
        print("CSV file not found!")
    except OSError as error:
        print("File error:", error)


def import_attendance_from_csv(state):
    students = state["students"]
    attendance = state["attendance"]
    try:
        with open(NEW_ATTENDANCE_CSV, "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            next(reader, None)
            imported_count = 0
            skipped_count = 0
            for row in reader:
                if len(row) < 3:
                    skipped_count += 1
                    continue
                student_id = find_student_by_id(students, row[0])
                if student_id is None:
                    skipped_count += 1
                    continue
                normalized_date = parse_attendance_date(row[1].strip())
                if normalized_date is None:
                    skipped_count += 1
                    continue
                status = row[2].strip().capitalize()
                if status not in ("Present", "Absent"):
                    skipped_count += 1
                    continue
                attendance.setdefault(student_id, {})[normalized_date] = status
                imported_count += 1
            if imported_count > 0:
                save_data(students, state["grades"], attendance, state["last_student_id"])
                print(f"Attendance imported successfully! ({imported_count} imported, {skipped_count} skipped)")
            else:
                print(f"No attendance records were imported! ({skipped_count} skipped)")
    except FileNotFoundError:
        print("CSV file not found!")
    except OSError as error:
        print("File error:", error)


def add_student(state):
    name = input("Enter student name: ").strip()
    if not name:
        print("Name cannot be empty!")
        return
    student_id, state["last_student_id"] = generate_student_id(state["last_student_id"])
    state["students"][student_id] = name
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    print("Student added successfully!")
    print("Student ID:", student_id)


def view_students(students):
    if not students:
        print("No students available!")
        return
    print("Students list:")
    for student_id, name in students.items():
        print("ID:", student_id, "| Name:", name)


def _set_student_grade(state, prompt):
    student_id = get_student_or_notify(state["students"])
    if student_id is None:
        return False
    grade = prompt_grade(prompt)
    if grade is None:
        return False
    state["grades"][student_id] = grade
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    return True


def add_student_grade(state):
    if _set_student_grade(state, "Enter student grade: "):
        print("Grade added successfully!")


def update_student_grade(state):
    if _set_student_grade(state, "Enter new grade: "):
        print("Grade updated successfully!")


def view_student_grades(students, grades):
    if not grades:
        print("No grades available!")
        return
    for student_id, grade in grades.items():
        print("ID:", student_id, "| Name:", students.get(student_id, "Unknown"), "| Grade:", grade)


def calculate_class_average(grades):
    if not grades:
        print("No grades available!")
        return
    print("Class average:", round(sum(grades.values()) / len(grades), 2))


def search_student(students, grades):
    query = input("Enter student name: ").strip().lower()
    if not query:
        print("Please enter a search term!")
        return
    matches = [(student_id, name) for student_id, name in students.items() if query in name.lower()]
    if not matches:
        print("Student not found!")
        return
    for student_id, name in matches:
        print("ID:", student_id)
        print("Name:", name)
        print("Grade:", grades.get(student_id, "No grade available"))


def delete_student(state):
    student_id = get_student_or_notify(state["students"])
    if student_id is None:
        return
    state["students"].pop(student_id)
    state["grades"].pop(student_id, None)
    state["attendance"].pop(student_id, None)
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    print("Student deleted successfully!")


def view_student_details(students, grades, attendance):
    student_id = get_student_or_notify(students)
    if student_id is None:
        return
    print("\nStudent Details:")
    print("ID:", student_id)
    print("Name:", students[student_id])
    print("Grade:", grades.get(student_id, "No grade available"))
    print("Attendance:", attendance.get(student_id, {}))


def sort_students(students):
    if not students:
        print("No students available!")
        return
    sorted_students = sorted(students.items(), key=lambda item: item[1].lower())
    print("\nStudents sorted by name:")
    for student_id, name in sorted_students:
        print("ID:", student_id, "| Name:", name)


def view_highest_and_lowest_grade(students, grades):
    if not grades:
        print("No grades available!")
        return
    highest_id = max(grades, key=grades.get)
    lowest_id = min(grades, key=grades.get)
    print("\nHighest Grade:")
    print("ID:", highest_id)
    print("Name:", students.get(highest_id, "Unknown"))
    print("Grade:", grades[highest_id])
    print("\nLowest Grade:")
    print("ID:", lowest_id)
    print("Name:", students.get(lowest_id, "Unknown"))
    print("Grade:", grades[lowest_id])


def view_passed_and_failed_students(students, grades):
    if not grades:
        print("No grades available!")
        return
    for student_id, grade in grades.items():
        status = "Passed" if grade >= PASS_MARK else "Failed"
        print(f"{status}:", student_id, "|", students.get(student_id, "Unknown"), "| Grade:", grade)


def record_attendance(state):
    student_id = get_student_or_notify(state["students"])
    if student_id is None:
        return
    date = prompt_date()
    if date is None:
        return
    status = prompt_attendance_status("Enter status (Present/Absent): ")
    if status is None:
        return
    state["attendance"].setdefault(student_id, {})[date] = status
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    print("Attendance recorded successfully.")


def view_student_attendance(students, attendance):
    student_id = get_student_or_notify(students)
    if student_id is None:
        return
    records = attendance.get(student_id, {})
    if not records:
        print("No attendance records available!")
        return
    print("\nAttendance for:", students[student_id])
    print("Student ID:", student_id)
    for date, status in records.items():
        print(date, ":", status)


def calculate_student_attendance_percentage(students, attendance):
    student_id = get_student_or_notify(students)
    if student_id is None:
        return
    records = attendance.get(student_id, {})
    total_days, _, _, percentage = calculate_attendance_stats(records)
    if total_days > 0 and percentage is not None:
        print("Student:", students[student_id])
        print("Student ID:", student_id)
        print("Attendance percentage:", round(percentage, 2), "%")
    else:
        print("No attendance records available!")


def view_attendance_summary(students, attendance):
    if not attendance:
        print("No attendance records available!")
        return
    for student_id, records in attendance.items():
        total_days, present_days, absent_days, percentage = calculate_attendance_stats(records)
        print("\nStudent:", students.get(student_id, "Unknown"))
        print("Student ID:", student_id)
        print("Present days:", present_days)
        print("Absent days:", absent_days)
        if total_days > 0 and percentage is not None:
            print("Attendance percentage:", round(percentage, 2), "%")
        else:
            print("Attendance percentage: N/A (no records)")


def update_attendance(state):
    student_id = get_student_or_notify(state["students"])
    if student_id is None:
        return
    date = prompt_date()
    if date is None:
        return
    records = state["attendance"].get(student_id, {})
    if date not in records:
        print("No attendance record found for this date!")
        return
    status = prompt_attendance_status("Enter new status (Present/Absent): ")
    if status is None:
        return
    records[date] = status
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    print("Attendance updated successfully.")


def delete_attendance_record(state):
    student_id = get_student_or_notify(state["students"])
    if student_id is None:
        return
    date = prompt_date()
    if date is None:
        return
    records = state["attendance"].get(student_id, {})
    if date not in records:
        print("No attendance record found for this date!")
        return
    records.pop(date)
    save_data(state["students"], state["grades"], state["attendance"], state["last_student_id"])
    print("Attendance record deleted successfully!")


def view_overall_attendance_statistics(students, attendance):
    total_present = 0
    total_absent = 0
    for records in attendance.values():
        _, present_days, absent_days, _ = calculate_attendance_stats(records)
        total_present += present_days
        total_absent += absent_days
    total_records = total_present + total_absent
    if total_records > 0:
        print("Total students:", len(students))
        print("Total present records:", total_present)
        print("Total absent records:", total_absent)
        print("Overall attendance percentage:", round((total_present / total_records) * 100, 2), "%")
    else:
        print("No attendance records available!")


def search_student_by_id(students, grades):
    student_id = get_student_or_notify(students)
    if student_id is None:
        return
    print("\nStudent found!")
    print("ID:", student_id)
    print("Name:", students[student_id])
    print("Grade:", grades.get(student_id, "No grade available"))


def view_all_student_ids(students):
    if not students:
        print("No students available!")
        return
    print("\nAll student IDs:")
    for student_id, name in students.items():
        print("ID:", student_id, "| Name:", name)


def search_students_by_grade_range(students, grades):
    try:
        min_grade = float(input("Enter minimum grade: "))
        max_grade = float(input("Enter maximum grade: "))
    except ValueError:
        print("Please enter valid numbers!")
        return

    if min_grade > max_grade:
        print("Invalid grade range!")
        return
    matches = [(student_id, grade) for student_id, grade in grades.items() if min_grade <= grade <= max_grade]
    if not matches:
        print("No student found in this range.")
        return
    for student_id, grade in matches:
        print(students.get(student_id, "Unknown"), "| Grade:", grade)


def count_passed_and_failed_students(grades):
    if not grades:
        print("No grades available!")
        return
    passed = sum(1 for grade in grades.values() if grade >= PASS_MARK)
    print("Passed students:", passed)
    print("Failed students:", len(grades) - passed)


def calculate_grade_distribution(grades):
    if not grades:
        print("No grades available!")
        return
    distribution = {
        "A (90-100)": 0,
        "B (80-89)": 0,
        "C (70-79)": 0,
        "D (60-69)": 0,
        "F (Below 60)": 0
    }
    for grade in grades.values():
        if grade >= 90:
            distribution["A (90-100)"] += 1
        elif grade >= 80:
            distribution["B (80-89)"] += 1
        elif grade >= 70:
            distribution["C (70-79)"] += 1
        elif grade >= 60:
            distribution["D (60-69)"] += 1
        else:
            distribution["F (Below 60)"] += 1
    for category, count in distribution.items():
        print(category, ":", count)


def calculate_average_attendance(attendance):
    if not attendance:
        print("No attendance records available!")
        return
    percentages = [
        percentage
        for records in attendance.values()
        for total_days, _, _, percentage in [calculate_attendance_stats(records)]
        if total_days > 0 and percentage is not None
    ]
    if not percentages:
        print("No attendance records available!")
        return
    print("Average attendance:", round(sum(percentages) / len(percentages), 2), "%")


def view_attendance_by_date(students, attendance):
    date = prompt_date()
    if date is None:
        return
    found = False
    for student_id, records in attendance.items():
        for saved_date, status in records.items():
            if parse_attendance_date(saved_date) == date:
                print("ID:", student_id, "| Name:", students.get(student_id, "Unknown"), "| Status:", status)
                found = True
                break
    if not found:
        print("No attendance records found for this date!")


def print_menu():
    print("\nStudent Menu")
    print("1.Add Student")
    print("2.View Students")
    print("3.Add student grade")
    print("4.View student grades")
    print("5.Calculate class average")
    print("6.Search for a student")
    print("7.Delete student")
    print("8.Update student grade")
    print("9.View student details")
    print("10.Sort students")
    print("11.View highest and lowest grade")
    print("12.View passed and failed students")
    print("13.Record attendance")
    print("14.View student attendance")
    print("15.Calculate attendance percentage")
    print("16.View attendance summary")
    print("17.Update attendance")
    print("18.Delete attendance record")
    print("19.View overall attendance statistics")
    print("20.Export data to CSV")
    print("21.Export attendance to CSV")
    print("22.Import student from CSV")
    print("23.Import grades from CSV")
    print("24.Search student by ID")
    print("25.View all student IDs")
    print("26.Count total students")
    print("27.Search students by grade range")
    print("28.Count passed and failed students")
    print("29.Calculate grade distribution")
    print("30.Calculate average attendance")
    print("31.View attendance by date")
    print("32.Import attendance from CSV")
    print("33.Exit")


def main():
    students, grades, attendance, last_student_id = load_data()
    state = {
        "students": students,
        "grades": grades,
        "attendance": attendance,
        "last_student_id": last_student_id
    }
    actions = {
        "1": lambda: add_student(state),
        "2": lambda: view_students(state["students"]),
        "3": lambda: add_student_grade(state),
        "4": lambda: view_student_grades(state["students"], state["grades"]),
        "5": lambda: calculate_class_average(state["grades"]),
        "6": lambda: search_student(state["students"], state["grades"]),
        "7": lambda: delete_student(state),
        "8": lambda: update_student_grade(state),
        "9": lambda: view_student_details(state["students"], state["grades"], state["attendance"]),
        "10": lambda: sort_students(state["students"]),
        "11": lambda: view_highest_and_lowest_grade(state["students"], state["grades"]),
        "12": lambda: view_passed_and_failed_students(state["students"], state["grades"]),
        "13": lambda: record_attendance(state),
        "14": lambda: view_student_attendance(state["students"], state["attendance"]),
        "15": lambda: calculate_student_attendance_percentage(state["students"], state["attendance"]),
        "16": lambda: view_attendance_summary(state["students"], state["attendance"]),
        "17": lambda: update_attendance(state),
        "18": lambda: delete_attendance_record(state),
        "19": lambda: view_overall_attendance_statistics(state["students"], state["attendance"]),
        "20": lambda: export_to_csv(state["students"], state["grades"]),
        "21": lambda: export_attendance_to_csv(state["students"], state["attendance"]),
        "22": lambda: import_students_from_csv(state),
        "23": lambda: import_grades_from_csv(state),
        "24": lambda: search_student_by_id(state["students"], state["grades"]),
        "25": lambda: view_all_student_ids(state["students"]),
        "26": lambda: print("Total students:", len(state["students"])),
        "27": lambda: search_students_by_grade_range(state["students"], state["grades"]),
        "28": lambda: count_passed_and_failed_students(state["grades"]),
        "29": lambda: calculate_grade_distribution(state["grades"]),
        "30": lambda: calculate_average_attendance(state["attendance"]),
        "31": lambda: view_attendance_by_date(state["students"], state["attendance"]),
        "32": lambda: import_attendance_from_csv(state),
    }
    while True:
        print_menu()
        choice = input("Choose an option: ").strip()
        if choice == "33":
            print("Goodbye!")
            break
        action = actions.get(choice)
        if action:
            action()
        else:
            print("Invalid choice!")


if __name__ == "__main__":
    main()
    