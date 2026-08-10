import sqlite3

# Create a new SQLite database file (separate from our chat memory!)
conn = sqlite3.connect('company_data.db')
cursor = conn.cursor()

# Create an employees table
cursor.execute('''
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    salary INTEGER NOT NULL
)
''')

# Insert some fake data
fake_employees = [
    ('Alice', 'Engineering', 120000),
    ('Bob', 'Engineering', 110000),
    ('Charlie', 'Sales', 90000),
    ('Diana', 'HR', 85000),
    ('Mrigasrish Thakur', 'Executive', 500000)
]

cursor.executemany('INSERT INTO employees (name, department, salary) VALUES (?, ?, ?)', fake_employees)
conn.commit()
conn.close()

print("Business database 'company_data.db' created successfully!")

