import csv
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

DB_FILE = "students.db"


def connect_db():
    return sqlite3.connect(DB_FILE)


def setup_database():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                course TEXT NOT NULL,
                email TEXT,
                phone TEXT
            )
        """)


class StudentManagementSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Management System")
        self.root.geometry("1000x650")
        self.root.minsize(850, 550)

        self.selected_record_id = None
        self.build_interface()
        self.load_students()

    def build_interface(self):
        header = tk.Frame(self.root, bg="#17365D", height=90)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="STUDENT MANAGEMENT SYSTEM",
            bg="#17365D", fg="white", font=("Arial", 21, "bold")
        ).pack(pady=(16, 2))
        tk.Label(
            header, text="Manage student records easily",
            bg="#17365D", fg="#DCE6F1", font=("Arial", 10)
        ).pack()

        content = ttk.Frame(self.root, padding=18)
        content.pack(fill="both", expand=True)

        form = ttk.LabelFrame(content, text="Student Information", padding=14)
        form.pack(fill="x")

        self.student_id_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.course_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.search_var = tk.StringVar()

        fields = [
            ("Student ID", self.student_id_var),
            ("Full Name", self.name_var),
            ("Course / Programme", self.course_var),
            ("Email", self.email_var),
            ("Phone", self.phone_var),
        ]

        for index, (label, variable) in enumerate(fields):
            row, col = divmod(index, 3)
            cell = ttk.Frame(form)
            cell.grid(row=row, column=col, padx=8, pady=7, sticky="ew")
            ttk.Label(cell, text=label).pack(anchor="w")
            ttk.Entry(cell, textvariable=variable, width=32).pack(fill="x", pady=(3, 0))
            form.columnconfigure(col, weight=1)

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=3, pady=(10, 0))
        ttk.Button(buttons, text="Add Student", command=self.add_student).pack(side="left", padx=5)
        ttk.Button(buttons, text="Update Selected", command=self.update_student).pack(side="left", padx=5)
        ttk.Button(buttons, text="Delete Selected", command=self.delete_student).pack(side="left", padx=5)
        ttk.Button(buttons, text="Clear Form", command=self.clear_form).pack(side="left", padx=5)

        toolbar = ttk.Frame(content)
        toolbar.pack(fill="x", pady=(16, 8))
        ttk.Label(toolbar, text="Search students:").pack(side="left")
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=35)
        search_entry.pack(side="left", padx=8)
        search_entry.bind("<KeyRelease>", lambda event: self.load_students())
        ttk.Button(toolbar, text="Show All", command=self.show_all).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Export CSV", command=self.export_csv).pack(side="right", padx=4)

        table_frame = ttk.LabelFrame(content, text="Student Records", padding=8)
        table_frame.pack(fill="both", expand=True)

        columns = ("student_id", "name", "course", "email", "phone")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=13)
        headings = {
            "student_id": "Student ID",
            "name": "Full Name",
            "course": "Course / Programme",
            "email": "Email",
            "phone": "Phone"
        }
        widths = {"student_id": 120, "name": 190, "course": 190, "email": 230, "phone": 120}
        for col in columns:
            self.table.heading(col, text=headings[col])
            self.table.column(col, width=widths[col], minwidth=80)
        self.table.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self.select_student)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(content, textvariable=self.status_var, anchor="w").pack(fill="x", pady=(8, 0))

    def get_form_values(self):
        return (
            self.student_id_var.get().strip(),
            self.name_var.get().strip(),
            self.course_var.get().strip(),
            self.email_var.get().strip(),
            self.phone_var.get().strip()
        )

    def validate_form(self):
        student_id, name, course, email, phone = self.get_form_values()
        if not student_id or not name or not course:
            messagebox.showwarning(
                "Missing information",
                "Please enter Student ID, Full Name and Course / Programme."
            )
            return None
        return student_id, name, course, email, phone

    def add_student(self):
        values = self.validate_form()
        if not values:
            return
        try:
            with connect_db() as conn:
                conn.execute(
                    """INSERT INTO students(student_id, name, course, email, phone)
                       VALUES (?, ?, ?, ?, ?)""", values
                )
            self.load_students()
            self.clear_form()
            messagebox.showinfo("Success", "Student record added successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Student ID", "That Student ID already exists.")

    def update_student(self):
        if self.selected_record_id is None:
            messagebox.showwarning("Select a student", "Select a student record from the table first.")
            return
        values = self.validate_form()
        if not values:
            return
        try:
            with connect_db() as conn:
                conn.execute(
                    """UPDATE students
                       SET student_id=?, name=?, course=?, email=?, phone=?
                       WHERE id=?""",
                    (*values, self.selected_record_id)
                )
            self.load_students()
            self.clear_form()
            messagebox.showinfo("Success", "Student record updated successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Student ID", "Another student already uses that Student ID.")

    def delete_student(self):
        if self.selected_record_id is None:
            messagebox.showwarning("Select a student", "Select a student record from the table first.")
            return
        if not messagebox.askyesno("Confirm deletion", "Delete the selected student record?"):
            return
        with connect_db() as conn:
            conn.execute("DELETE FROM students WHERE id=?", (self.selected_record_id,))
        self.load_students()
        self.clear_form()
        messagebox.showinfo("Deleted", "Student record deleted.")

    def select_student(self, event=None):
        selected = self.table.selection()
        if not selected:
            return
        values = self.table.item(selected[0], "values")
        self.student_id_var.set(values[0])
        self.name_var.set(values[1])
        self.course_var.set(values[2])
        self.email_var.set(values[3])
        self.phone_var.set(values[4])

        with connect_db() as conn:
            row = conn.execute(
                "SELECT id FROM students WHERE student_id=?", (values[0],)
            ).fetchone()
        self.selected_record_id = row[0] if row else None
        self.status_var.set(f"Selected student: {values[1]}")

    def load_students(self):
        for item in self.table.get_children():
            self.table.delete(item)
        keyword = self.search_var.get().strip()
        with connect_db() as conn:
            if keyword:
                rows = conn.execute("""
                    SELECT student_id, name, course, email, phone
                    FROM students
                    WHERE student_id LIKE ? OR name LIKE ? OR course LIKE ?
                       OR email LIKE ? OR phone LIKE ?
                    ORDER BY name
                """, tuple([f"%{keyword}%"] * 5)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT student_id, name, course, email, phone
                    FROM students ORDER BY name
                """).fetchall()
        for row in rows:
            self.table.insert("", "end", values=row)
        self.status_var.set(f"Showing {len(rows)} student record(s).")

    def show_all(self):
        self.search_var.set("")
        self.load_students()

    def clear_form(self):
        for variable in (
            self.student_id_var, self.name_var, self.course_var,
            self.email_var, self.phone_var
        ):
            variable.set("")
        self.selected_record_id = None
        for item in self.table.selection():
            self.table.selection_remove(item)
        self.status_var.set("Form cleared.")

    def export_csv(self):
        with connect_db() as conn:
            rows = conn.execute("""
                SELECT student_id, name, course, email, phone
                FROM students ORDER BY name
            """).fetchall()
        if not rows:
            messagebox.showinfo("Export", "There are no student records to export.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="student_records.csv"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(["Student ID", "Full Name", "Course", "Email", "Phone"])
            writer.writerows(rows)
        messagebox.showinfo("Export complete", f"Student records exported to:\n{path}")


if __name__ == "__main__":
    setup_database()
    root = tk.Tk()
    app = StudentManagementSystem(root)
    root.mainloop()
