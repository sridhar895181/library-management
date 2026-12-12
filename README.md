# Library Management System (Python + SQLite)

A local Flask web application based on the Library Management System presentation. It uses Python and SQLite; MySQL is not required.

## Requirements
- Python 3.10 or newer
- A web browser

## Run on Windows PowerShell
Open PowerShell in this folder and run:

```powershell
py -m pip install -r requirements.txt
py seed_demo.py
py app.py
```

Open http://127.0.0.1:5000 in your browser. Keep the PowerShell window open while using the app. Press Ctrl+C to stop it.

## Demo login accounts
| Role | Username | Password |
|---|---|---|
| Administrator | admin | Admin@123 |
| Librarian | librarian | Lib@123 |
| Member | member | Member@123 |

Change demo passwords before using real information.

## Features
- Role-based login (Admin, Librarian, Member)
- Add, edit, delete and search books
- Register and activate/deactivate members
- Issue and return books
- Automatic overdue fine calculation (default ₹2/day)
- Fine payment status and reports

## Database
The app automatically uses the local `library.db` SQLite file in this project folder. `py seed_demo.py` creates the database, tables, sample categories/books and demo users. No MySQL installation or server is needed.

## Project structure
- `app.py` — Flask application and Python backend
- `seed_demo.py` — initializes database and demo accounts
- `schema.sql` — SQLite database structure and sample data
- `templates/` — HTML pages
- `static/css/style.css` — styling

This is an educational local demonstration. For public deployment, add CSRF protection, HTTPS, secure production configuration, backups and a production WSGI server.
