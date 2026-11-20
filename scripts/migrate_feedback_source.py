
import sqlite3
from pathlib import Path

# Locate the existing SQLite database
project_dir = Path(__file__).resolve().parent.parent
db_path = project_dir / "data" / "feedback.db"

def migrate():
    if not db_path.exists():
        print("ERROR: Database file not found!")
        print("Expected location:", db_path)
        return

    connection = sqlite3.connect(str(db_path))

    try:
        cursor = connection.cursor()

        # Check whether column already exists
        cursor.execute("PRAGMA table_info(feedback)")
        columns = [row[1] for row in cursor.fetchall()]

        if "data_source" not in columns:
            cursor.execute("""
                ALTER TABLE feedback
                ADD COLUMN data_source VARCHAR(20)
                NOT NULL DEFAULT 'SYNTHETIC'
            """)
            print("data_source column created successfully!")
        else:
            print("data_source column already exists.")

        # Count feedback records by source
        cursor.execute("""
            SELECT data_source, COUNT(*)
            FROM feedback
            GROUP BY data_source
        """)

        print("\nFeedback counts:")
        for source, count in cursor.fetchall():
            print(f"{source}: {count}")

        connection.commit()
        print("\nMigration completed!")

    except Exception as error:
        connection.rollback()
        print("Migration failed:", error)

    finally:
        connection.close()

if __name__ == "__main__":
    migrate()
