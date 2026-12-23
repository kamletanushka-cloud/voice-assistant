import sqlite3


def get_connection():
    connection = sqlite3.connect("database/assistant.db")
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():

    connection = get_connection()

    for table in ["reminders", "notes", "tasks"]:
        connection.execute(f"""
            CREATE TABLE IF NOT EXISTS {table} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    connection.commit()
    connection.close()

    print("Database and tables created successfully!")


if __name__ == "__main__":
    create_tables()