
import sqlite3
import webbrowser
from threading import Timer
from datetime import date, timedelta
from functools import wraps

from flask import (
    Flask, request, redirect, url_for,
    session, flash, render_template_string
)
from werkzeug.security import generate_password_hash, check_password_hash

# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.secret_key = "library-management-secret-key-change-this"

DATABASE = "library.db"
FINE_PER_DAY = 2


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# CREATE DATABASE TABLES
# --------------------------------------------------

def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT DEFAULT 'Active'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE,
            category TEXT,
            quantity INTEGER NOT NULL DEFAULT 1
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            issue_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            fine REAL DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(book_id) REFERENCES books(id)
        )
    """)

    # Create default accounts if they do not exist
    accounts = [
        ("admin", "Admin@123", "Administrator", "admin"),
        ("librarian", "Lib@123", "Librarian", "librarian"),
        ("member", "Member@123", "Library Member", "member")
    ]

    for username, password, name, role in accounts:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if not existing:
            conn.execute("""
                INSERT INTO users (username, password, name, role)
                VALUES (?, ?, ?, ?)
            """, (
                username,
                generate_password_hash(password),
                name,
                role
            ))

    # Add sample books if the catalogue is empty
    count = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    if count == 0:
        sample_books = [
            ("Python Programming", "John Smith", "ISBN001", "Programming", 5),
            ("Database Management", "Ramakrishnan", "ISBN002", "Computer Science", 4),
            ("Engineering Mathematics", "B.S. Grewal", "ISBN003", "Mathematics", 3),
            ("Computer Networks", "Andrew Tanenbaum", "ISBN004", "Computer Science", 4),
            ("Operating Systems", "Galvin", "ISBN005", "Programming", 3)
        ]

        conn.executemany("""
            INSERT INTO books (title, author, isbn, category, quantity)
            VALUES (?, ?, ?, ?, ?)
        """, sample_books)

    conn.commit()
    conn.close()


# --------------------------------------------------
# LOGIN REQUIRED DECORATOR
# --------------------------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(function):
        @wraps(function)
        @login_required
        def wrapper(*args, **kwargs):
            if session.get("role") not in roles:
                return "Access denied. You do not have permission.", 403
            return function(*args, **kwargs)
        return wrapper
    return decorator


# --------------------------------------------------
# HTML DESIGN
# --------------------------------------------------

PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Library Management System</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f1f4f9;
            margin: 0;
            padding: 0;
        }

        header {
            background: #183153;
            color: white;
            padding: 18px;
            text-align: center;
        }

        nav {
            background: #24466f;
            padding: 13px;
            text-align: center;
        }

        nav a {
            color: white;
            text-decoration: none;
            margin: 10px;
            font-weight: bold;
        }

        .container {
            background: white;
            max-width: 1100px;
            margin: 25px auto;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 2px 10px #ddd;
        }

        input, select {
            padding: 10px;
            margin: 7px 0;
            width: 95%;
            border: 1px solid #ccc;
            border-radius: 5px;
        }

        button, .btn {
            background: #24466f;
            color: white;
            padding: 10px 16px;
            border: none;
            border-radius: 5px;
            text-decoration: none;
            cursor: pointer;
            display: inline-block;
            margin: 3px;
        }

        .delete {
            background: #c0392b;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }

        th, td {
            border: 1px solid #ddd;
            padding: 11px;
            text-align: left;
        }

        th {
            background: #24466f;
            color: white;
        }

        .card {
            display: inline-block;
            background: #e8eff8;
            padding: 20px;
            margin: 10px;
            border-radius: 8px;
            min-width: 150px;
        }

        .message {
            background: #e7f5e8;
            padding: 12px;
            margin: 10px 0;
            border-radius: 5px;
        }

        .login {
            max-width: 400px;
            margin: 70px auto;
        }
    </style>
</head>

<body>

<header>
    <h1>Library Management System</h1>
    <p>Python and SQLite Based Application</p>
</header>

{% if session.get('user_id') %}
<nav>
    <a href="{{ url_for('dashboard') }}">Dashboard</a>
    <a href="{{ url_for('books') }}">Books</a>

    {% if session.get('role') in ['admin', 'librarian'] %}
        <a href="{{ url_for('add_book') }}">Add Book</a>
        <a href="{{ url_for('issue_book') }}">Issue Book</a>
        <a href="{{ url_for('reports') }}">Reports</a>
    {% endif %}

    {% if session.get('role') == 'admin' %}
        <a href="{{ url_for('members') }}">Members</a>
    {% endif %}

    <a href="{{ url_for('logout') }}">Logout</a>
</nav>
{% endif %}

<div class="container">

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    {{ content|safe }}

</div>

</body>
</html>
"""


def page(content, **kwargs):
    return render_template_string(
        PAGE,
        content=render_template_string(content, **kwargs)
    )


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            if user["status"] != "Active":
                flash("Your account is inactive.")
                return redirect(url_for("login"))

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return page("""
        <div class="login">
            <h2>Login</h2>

            <form method="POST">
                <label>Username</label>
                <input name="username" required>

                <label>Password</label>
                <input type="password" name="password" required>

                <button type="submit">Login</button>
            </form>

            <p>Demo accounts:</p>
            <p>Admin: admin / Admin@123</p>
            <p>Librarian: librarian / Lib@123</p>
            <p>Member: member / Member@123</p>
        </div>
    """)


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    conn = get_db()

    total_books = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    total_copies = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM books"
    ).fetchone()[0]

    issued_books = conn.execute("""
        SELECT COUNT(*) FROM issues
        WHERE return_date IS NULL
    """).fetchone()[0]

    total_members = conn.execute("""
        SELECT COUNT(*) FROM users
        WHERE role = 'member'
    """).fetchone()[0]

    conn.close()

    return page("""
        <h2>Welcome, {{ name }}</h2>
        <p>Role: <b>{{ role }}</b></p>

        <div class="card">
            <h3>{{ total_books }}</h3>
            <p>Book Titles</p>
        </div>

        <div class="card">
            <h3>{{ total_copies }}</h3>
            <p>Total Copies</p>
        </div>

        <div class="card">
            <h3>{{ issued_books }}</h3>
            <p>Books Issued</p>
        </div>

        <div class="card">
            <h3>{{ total_members }}</h3>
            <p>Total Members</p>
        </div>

        <h3>Library Management System</h3>
        <p>Use the navigation menu to manage library activities.</p>
    """,
    name=session["name"],
    role=session["role"],
    total_books=total_books,
    total_copies=total_copies,
    issued_books=issued_books,
    total_members=total_members
    )


# --------------------------------------------------
# VIEW AND SEARCH BOOKS
# --------------------------------------------------

@app.route("/books")
@login_required
def books():

    search = request.args.get("search", "")

    conn = get_db()

    all_books = conn.execute("""
        SELECT * FROM books
        WHERE title LIKE ?
        OR author LIKE ?
        OR isbn LIKE ?
        OR category LIKE ?
        ORDER BY id DESC
    """, (
        "%" + search + "%",
        "%" + search + "%",
        "%" + search + "%",
        "%" + search + "%"
    )).fetchall()

    conn.close()

    return page("""
        <h2>Book Catalogue</h2>

        <form method="GET">
            <input name="search"
                   placeholder="Search title, author, ISBN or category"
                   value="{{ search }}">
            <button>Search</button>
        </form>

        <table>
            <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Author</th>
                <th>ISBN</th>
                <th>Category</th>
                <th>Copies</th>
                {% if role in ['admin', 'librarian'] %}
                    <th>Action</th>
                {% endif %}
            </tr>

            {% for book in all_books %}
            <tr>
                <td>{{ book.id }}</td>
                <td>{{ book.title }}</td>
                <td>{{ book.author }}</td>
                <td>{{ book.isbn or '' }}</td>
                <td>{{ book.category or '' }}</td>
                <td>{{ book.quantity }}</td>

                {% if role in ['admin', 'librarian'] %}
                <td>
                    <a class="btn"
                       href="{{ url_for('edit_book', book_id=book.id) }}">
                       Edit
                    </a>

                    {% if role == 'admin' %}
                    <form method="POST"
                          action="{{ url_for('delete_book', book_id=book.id) }}"
                          style="display:inline"
                          onsubmit="return confirm('Delete this book?')">
                        <button class="delete">Delete</button>
                    </form>
                    {% endif %}
                </td>
                {% endif %}
            </tr>
            {% endfor %}
        </table>
    """,
    all_books=all_books,
    search=search,
    role=session["role"]
    )


# --------------------------------------------------
# ADD BOOK
# --------------------------------------------------

@app.route("/add_book", methods=["GET", "POST"])
@role_required("admin", "librarian")
def add_book():

    if request.method == "POST":

        title = request.form["title"]
        author = request.form["author"]
        isbn = request.form["isbn"]
        category = request.form["category"]
        quantity = request.form["quantity"]

        try:
            quantity = int(quantity)
            if quantity < 0:
                raise ValueError()

            conn = get_db()

            conn.execute("""
                INSERT INTO books
                (title, author, isbn, category, quantity)
                VALUES (?, ?, ?, ?, ?)
            """, (title, author, isbn or None, category, quantity))

            conn.commit()
            conn.close()

            flash("Book added successfully.")
            return redirect(url_for("books"))

        except ValueError:
            flash("Please enter a valid non-negative quantity.")
        except sqlite3.IntegrityError:
            flash("This ISBN already exists.")

    return page("""
        <h2>Add New Book</h2>

        <form method="POST">
            <label>Book Title</label>
            <input name="title" required>

            <label>Author</label>
            <input name="author" required>

            <label>ISBN</label>
            <input name="isbn">

            <label>Category</label>
            <input name="category">

            <label>Quantity</label>
            <input type="number" name="quantity" min="0" required>

            <button>Add Book</button>
        </form>
    """)


# --------------------------------------------------
# EDIT BOOK
# --------------------------------------------------

@app.route("/edit_book/<int:book_id>", methods=["GET", "POST"])
@role_required("admin", "librarian")
def edit_book(book_id):

    conn = get_db()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    if not book:
        conn.close()
        return "Book not found", 404

    if request.method == "POST":

        try:
            quantity = int(request.form["quantity"])

            if quantity < 0:
                raise ValueError()

            active = conn.execute("""
                SELECT COUNT(*) FROM issues
                WHERE book_id = ? AND return_date IS NULL
            """, (book_id,)).fetchone()[0]

            if quantity < active:
                flash("Quantity cannot be less than currently issued copies.")
            else:
                conn.execute("""
                    UPDATE books
                    SET title = ?, author = ?, isbn = ?,
                        category = ?, quantity = ?
                    WHERE id = ?
                """, (
                    request.form["title"],
                    request.form["author"],
                    request.form["isbn"] or None,
                    request.form["category"],
                    quantity,
                    book_id
                ))

                conn.commit()
                conn.close()

                flash("Book updated successfully.")
                return redirect(url_for("books"))

        except ValueError:
            flash("Enter a valid quantity.")
        except sqlite3.IntegrityError:
            flash("This ISBN is already used by another book.")

    conn.close()

    return page("""
        <h2>Edit Book</h2>

        <form method="POST">
            <label>Title</label>
            <input name="title" value="{{ book.title }}" required>

            <label>Author</label>
            <input name="author" value="{{ book.author }}" required>

            <label>ISBN</label>
            <input name="isbn" value="{{ book.isbn or '' }}">

            <label>Category</label>
            <input name="category" value="{{ book.category or '' }}">

            <label>Quantity</label>
            <input type="number" min="0" name="quantity"
                   value="{{ book.quantity }}" required>

            <button>Update Book</button>
        </form>
    """, book=book)


# --------------------------------------------------
# DELETE BOOK
# --------------------------------------------------

@app.route("/delete_book/<int:book_id>", methods=["POST"])
@role_required("admin")
def delete_book(book_id):

    conn = get_db()

    active = conn.execute("""
        SELECT COUNT(*) FROM issues
        WHERE book_id = ? AND return_date IS NULL
    """, (book_id,)).fetchone()[0]

    if active:
        conn.close()
        flash("Cannot delete a book that is currently issued.")
        return redirect(url_for("books"))

    conn.execute(
        "DELETE FROM books WHERE id = ?",
        (book_id,)
    )

    conn.commit()
    conn.close()

    flash("Book deleted successfully.")
    return redirect(url_for("books"))


# --------------------------------------------------
# MEMBER MANAGEMENT
# --------------------------------------------------

@app.route("/members", methods=["GET", "POST"])
@role_required("admin")
def members():

    conn = get_db()

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]
        name = request.form["name"]

        try:
            conn.execute("""
                INSERT INTO users (username, password, name, role)
                VALUES (?, ?, ?, 'member')
            """, (
                username,
                generate_password_hash(password),
                name
            ))

            conn.commit()
            flash("Member registered successfully.")

        except sqlite3.IntegrityError:
            flash("Username already exists.")

    all_members = conn.execute("""
        SELECT id, username, name, status
        FROM users
        WHERE role = 'member'
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return page("""
        <h2>Member Management</h2>

        <h3>Register Member</h3>

        <form method="POST">
            <label>Full Name</label>
            <input name="name" required>

            <label>Username</label>
            <input name="username" required>

            <label>Password</label>
            <input type="password" name="password" required>

            <button>Register Member</button>
        </form>

        <h3>Registered Members</h3>

        <table>
            <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Username</th>
                <th>Status</th>
                <th>Action</th>
            </tr>

            {% for member in all_members %}
            <tr>
                <td>{{ member.id }}</td>
                <td>{{ member.name }}</td>
                <td>{{ member.username }}</td>
                <td>{{ member.status }}</td>
                <td>
                    <form method="POST"
                          action="{{ url_for('toggle_member', user_id=member.id) }}">
                        <button>
                            {% if member.status == 'Active' %}
                                Deactivate
                            {% else %}
                                Activate
                            {% endif %}
                        </button>
                    </form>
                </td>
            </tr>
            {% endfor %}
        </table>
    """, all_members=all_members)


@app.route("/toggle_member/<int:user_id>", methods=["POST"])
@role_required("admin")
def toggle_member(user_id):

    conn = get_db()

    member = conn.execute("""
        SELECT status FROM users
        WHERE id = ? AND role = 'member'
    """, (user_id,)).fetchone()

    if member:
        new_status = (
            "Inactive" if member["status"] == "Active" else "Active"
        )

        conn.execute("""
            UPDATE users SET status = ?
            WHERE id = ? AND role = 'member'
        """, (new_status, user_id))

        conn.commit()

    conn.close()

    flash("Member status updated.")
    return redirect(url_for("members"))


# --------------------------------------------------
# ISSUE BOOK
# --------------------------------------------------

@app.route("/issue_book", methods=["GET", "POST"])
@role_required("admin", "librarian")
def issue_book():

    conn = get_db()

    if request.method == "POST":

        try:
            user_id = int(request.form["user_id"])
            book_id = int(request.form["book_id"])

            member = conn.execute("""
                SELECT id FROM users
                WHERE id = ? AND role = 'member' AND status = 'Active'
            """, (user_id,)).fetchone()

            book = conn.execute("""
                SELECT * FROM books WHERE id = ?
            """, (book_id,)).fetchone()

            issued_count = conn.execute("""
                SELECT COUNT(*) FROM issues
                WHERE book_id = ? AND return_date IS NULL
            """, (book_id,)).fetchone()[0]

            if not member:
                flash("Select a valid active member.")

            elif not book:
                flash("Book not found.")

            elif issued_count >= book["quantity"]:
                flash("No available copies of this book.")

            else:
                today = date.today()
                due = today + timedelta(days=14)

                conn.execute("""
                    INSERT INTO issues
                    (user_id, book_id, issue_date, due_date)
                    VALUES (?, ?, ?, ?)
                """, (
                    user_id,
                    book_id,
                    today.isoformat(),
                    due.isoformat()
                ))

                conn.commit()
                flash("Book issued successfully.")

                conn.close()
                return redirect(url_for("issue_book"))

        except ValueError:
            flash("Invalid member or book selection.")

    all_members = conn.execute("""
        SELECT id, name, username FROM users
        WHERE role = 'member' AND status = 'Active'
    """).fetchall()

    all_books = conn.execute("""
        SELECT * FROM books ORDER BY title
    """).fetchall()

    conn.close()

    return page("""
        <h2>Issue Book</h2>

        <form method="POST">

            <label>Select Member</label>
            <select name="user_id" required>
                <option value="">Select Member</option>
                {% for member in all_members %}
                    <option value="{{ member.id }}">
                        {{ member.name }} ({{ member.username }})
                    </option>
                {% endfor %}
            </select>

            <label>Select Book</label>
            <select name="book_id" required>
                <option value="">Select Book</option>
                {% for book in all_books %}
                    <option value="{{ book.id }}">
                        {{ book.title }} - {{ book.quantity }} copies
                    </option>
                {% endfor %}
            </select>

            <button>Issue Book</button>
        </form>

        <p>Loan period: 14 days.</p>
        <p>Late fine: ₹{{ fine_per_day }} per day.</p>
    """,
    all_members=all_members,
    all_books=all_books,
    fine_per_day=FINE_PER_DAY)


# --------------------------------------------------
# VIEW ISSUED BOOKS
# --------------------------------------------------

@app.route("/my_books")
@login_required
def my_books():

    conn = get_db()

    if session["role"] == "member":
        records = conn.execute("""
            SELECT issues.*, books.title
            FROM issues
            JOIN books ON issues.book_id = books.id
            WHERE issues.user_id = ?
            ORDER BY issues.id DESC
        """, (session["user_id"],)).fetchall()
    else:
        records = conn.execute("""
            SELECT issues.*, books.title, users.name
            FROM issues
            JOIN books ON issues.book_id = books.id
            JOIN users ON issues.user_id = users.id
            ORDER BY issues.id DESC
        """).fetchall()

    conn.close()

    return page("""
        <h2>Issued Book Records</h2>

        <table>
            <tr>
                <th>Book</th>
                {% if role != 'member' %}
                    <th>Member</th>
                {% endif %}
                <th>Issue Date</th>
                <th>Due Date</th>
                <th>Return Date</th>
                <th>Fine</th>
                {% if role in ['admin', 'librarian'] %}
                    <th>Action</th>
                {% endif %}
            </tr>

            {% for record in records %}
            <tr>
                <td>{{ record.title }}</td>

                {% if role != 'member' %}
                    <td>{{ record.name }}</td>
                {% endif %}

                <td>{{ record.issue_date }}</td>
                <td>{{ record.due_date }}</td>
                <td>{{ record.return_date or 'Not returned' }}</td>
                <td>₹{{ record.fine }}</td>

                {% if role in ['admin', 'librarian'] %}
                <td>
                    {% if not record.return_date %}
                    <form method="POST"
                          action="{{ url_for('return_book', issue_id=record.id) }}">
                        <button>Return</button>
                    </form>
                    {% else %}
                        Returned
                    {% endif %}
                </td>
                {% endif %}
            </tr>
            {% endfor %}
        </table>
    """, records=records, role=session["role"])


# --------------------------------------------------
# RETURN BOOK AND CALCULATE FINE
# --------------------------------------------------

@app.route("/return_book/<int:issue_id>", methods=["POST"])
@role_required("admin", "librarian")
def return_book(issue_id):

    conn = get_db()

    issue = conn.execute("""
        SELECT * FROM issues
        WHERE id = ? AND return_date IS NULL
    """, (issue_id,)).fetchone()

    if not issue:
        conn.close()
        flash("This book is already returned or the record does not exist.")
        return redirect(url_for("my_books"))

    today = date.today()
    due_date = date.fromisoformat(issue["due_date"])

    late_days = max(0, (today - due_date).days)
    fine = late_days * FINE_PER_DAY

    conn.execute("""
        UPDATE issues
        SET return_date = ?, fine = ?
        WHERE id = ?
    """, (today.isoformat(), fine, issue_id))

    conn.commit()
    conn.close()

    flash("Book returned successfully. Fine: ₹" + str(fine))

    return redirect(url_for("my_books"))


# --------------------------------------------------
# REPORTS
# --------------------------------------------------

@app.route("/reports")
@role_required("admin", "librarian")
def reports():

    conn = get_db()

    issued = conn.execute("""
        SELECT issues.*, books.title, users.name
        FROM issues
        JOIN books ON issues.book_id = books.id
        JOIN users ON issues.user_id = users.id
        WHERE issues.return_date IS NULL
        ORDER BY issues.due_date
    """).fetchall()

    returned = conn.execute("""
        SELECT issues.*, books.title, users.name
        FROM issues
        JOIN books ON issues.book_id = books.id
        JOIN users ON issues.user_id = users.id
        WHERE issues.return_date IS NOT NULL
        ORDER BY issues.id DESC
    """).fetchall()

    overdue = [
        item for item in issued
        if date.fromisoformat(item["due_date"]) < date.today()
    ]

    total_fines = conn.execute("""
        SELECT COALESCE(SUM(fine), 0) FROM issues
    """).fetchone()[0]

    conn.close()

    return page("""
        <h2>Library Reports</h2>

        <div class="card">
            <h3>{{ issued|length }}</h3>
            <p>Currently Issued</p>
        </div>

        <div class="card">
            <h3>{{ overdue|length }}</h3>
            <p>Overdue Books</p>
        </div>

        <div class="card">
            <h3>₹{{ total_fines }}</h3>
            <p>Recorded Fines</p>
        </div>

        <h3>Currently Issued Books</h3>

        <table>
            <tr>
                <th>Book</th>
                <th>Member</th>
                <th>Issue Date</th>
                <th>Due Date</th>
            </tr>

            {% for item in issued %}
            <tr>
                <td>{{ item.title }}</td>
                <td>{{ item.name }}</td>
                <td>{{ item.issue_date }}</td>
                <td>{{ item.due_date }}</td>
            </tr>
            {% endfor %}
        </table>

        <h3>Overdue Books</h3>

        <table>
            <tr>
                <th>Book</th>
                <th>Member</th>
                <th>Due Date</th>
            </tr>

            {% for item in overdue %}
            <tr>
                <td>{{ item.title }}</td>
                <td>{{ item.name }}</td>
                <td>{{ item.due_date }}</td>
            </tr>
            {% endfor %}
        </table>

        <h3>Returned Books and Fines</h3>

        <table>
            <tr>
                <th>Book</th>
                <th>Member</th>
                <th>Return Date</th>
                <th>Fine</th>
            </tr>

            {% for item in returned %}
            <tr>
                <td>{{ item.title }}</td>
                <td>{{ item.name }}</td>
                <td>{{ item.return_date }}</td>
                <td>₹{{ item.fine }}</td>
            </tr>
            {% endfor %}
        </table>
    """,
    issued=issued,
    overdue=overdue,
    returned=returned,
    total_fines=total_fines)


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    init_db()

    website_url = "http://127.0.0.1:5000"

    # Open website automatically
    Timer(
        1.5,
        lambda: webbrowser.open(website_url)
    ).start()

    # Start Flask server
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
