PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS categories (
  category_id INTEGER PRIMARY KEY AUTOINCREMENT,
  category_name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS users (
  user_id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('Admin','Librarian','Member')),
  is_active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS members (
  member_id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER UNIQUE,
  name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  join_date TEXT NOT NULL DEFAULT (date('now')),
  status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Inactive')),
  FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS books (
  book_id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  author TEXT NOT NULL,
  isbn TEXT UNIQUE,
  category_id INTEGER,
  total_copies INTEGER NOT NULL DEFAULT 1,
  available_copies INTEGER NOT NULL DEFAULT 1,
  FOREIGN KEY(category_id) REFERENCES categories(category_id) ON DELETE SET NULL,
  CHECK(total_copies >= 0 AND available_copies >= 0 AND available_copies <= total_copies)
);
CREATE TABLE IF NOT EXISTS issues (
  issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
  book_id INTEGER NOT NULL,
  member_id INTEGER NOT NULL,
  issue_date TEXT NOT NULL,
  due_date TEXT NOT NULL,
  return_date TEXT,
  FOREIGN KEY(book_id) REFERENCES books(book_id),
  FOREIGN KEY(member_id) REFERENCES members(member_id)
);
CREATE INDEX IF NOT EXISTS idx_issue_due ON issues(due_date, return_date);
CREATE TABLE IF NOT EXISTS fines (
  fine_id INTEGER PRIMARY KEY AUTOINCREMENT,
  issue_id INTEGER NOT NULL UNIQUE,
  days_late INTEGER NOT NULL,
  amount REAL NOT NULL,
  paid_status TEXT NOT NULL DEFAULT 'Unpaid' CHECK(paid_status IN ('Paid','Unpaid')),
  FOREIGN KEY(issue_id) REFERENCES issues(issue_id) ON DELETE CASCADE
);
INSERT OR IGNORE INTO categories(category_name) VALUES
('Computer Science'),('Mathematics'),('Mechanical Engineering'),('Science'),('Literature');
INSERT OR IGNORE INTO books(title,author,isbn,category_id,total_copies,available_copies) VALUES
('Python Programming','Reema Thareja','9780199480173',1,5,5),
('Database System Concepts','Abraham Silberschatz','9780078022159',1,3,3),
('Engineering Mathematics','B. S. Grewal','9788174091955',2,4,4);
