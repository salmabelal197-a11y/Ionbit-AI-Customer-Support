
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta


# Database configuration
DB_NAME = Path(__file__).with_name("company.db")


def connect():

    conn = sqlite3.connect(DB_NAME)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# =====================================
# Initialize database
# =====================================

def init_db():

    conn = connect()

    try:

        cursor = conn.cursor()

        # ==============================
        # 1. Customers table
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT UNIQUE,
                email TEXT UNIQUE
            )
        """)

        # ==============================
        # 2. Services table
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL
            )
        """)

        # ==============================
        # 3. Available slots
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS slots (
                service_id INTEGER,
                datetime TEXT,
                blocked INTEGER DEFAULT 0,

                PRIMARY KEY (service_id, datetime),

                FOREIGN KEY (service_id)
                REFERENCES services(id)
            )
        """)

        # ==============================
        # 4. Appointments table
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                service_id INTEGER NOT NULL,
                datetime TEXT NOT NULL,
                status TEXT DEFAULT 'Booked',

                FOREIGN KEY (customer_id)
                REFERENCES customers(id),

                FOREIGN KEY (service_id)
                REFERENCES services(id)
            )
        """)

        # Prevent duplicate bookings
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS unique_booking
            ON appointments(service_id, datetime)
            WHERE status = 'Booked'
        """)

        # ==============================
        # 5. Orders table
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                service_id INTEGER NOT NULL,
                status TEXT NOT NULL,

                FOREIGN KEY (customer_id)
                REFERENCES customers(id),

                FOREIGN KEY (service_id)
                REFERENCES services(id)
            )
        """)

        # ==============================
        # 6. Complaint tickets
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                related_item TEXT,
                status TEXT DEFAULT 'Open',

                FOREIGN KEY (customer_id)
                REFERENCES customers(id)
            )
        """)

        # ==============================
        # 7. Notifications
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (customer_id)
                REFERENCES customers(id)
            )
        """)

        # ==============================
        # 8. Human support requests
        # ==============================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS handoffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                reason TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',

                FOREIGN KEY (customer_id)
                REFERENCES customers(id)
            )
        """)

        # Check if this is the first run
        first_run = cursor.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0] == 0

        # ==============================
        # Insert demo data
        # ==============================

        if first_run:

            customers = [
                (1, "Ahmad", "0791234567", "ahmad@example.com"),
                (2, "Sara", "0790000002", "sara@example.com"),
                (3, "Omar", "0790000003", "omar@example.com"),
                (4, "Lina", "0790000004", "lina@example.com"),
                (5, "Ali", "0790000005", "ali@example.com"),
                (6, "Noor", "0790000006", "noor@example.com"),
                (7, "Khaled", "0790000007", "khaled@example.com"),
                (8, "Hala", "0790000008", "hala@example.com"),
                (9, "Yazan", "0790000009", "yazan@example.com"),
                (10, "Mariam", "0790000010", "mariam@example.com")
            ]

            cursor.executemany(
                "INSERT INTO customers VALUES (?, ?, ?, ?)",
                customers
            )

            # Services and prices
            services = [
                (1, "استشارة تقنية", 25),
                (2, "تصميم موقع إلكتروني", 300),
                (3, "تصميم تطبيق موبايل", 500),
                (4, "تصميم جرافيك", 100),
                (5, "صيانة ودعم تقني", 50)
            ]

            cursor.executemany(
                "INSERT INTO services VALUES (?, ?, ?)",
                services
            )

            # Order statuses
            statuses = [
                "Pending",
                "In Progress",
                "Completed",
                "Cancelled",
                "Under Review"
            ]

            # Create 15 demo orders
            for i in range(15):

                cursor.execute("""
                    INSERT INTO orders VALUES (?, ?, ?, ?)
                """, (
                    1024 + i,
                    (i % 10) + 1,
                    (i % 5) + 1,
                    statuses[i % 5]
                ))

        # ==============================
        # Generate appointment schedule
        # ==============================

        today = datetime.now().date()

        times = [
            "09:00",
            "10:00",
            "11:00",
            "12:00",
            "12:30",
            "15:00"
        ]

        # Generate slots for 14 days
        for day in range(14):

            date = today + timedelta(days=day)

            # Friday and Saturday are closed
            blocked = int(date.weekday() in (4, 5))

            for service_id in range(1, 6):

                for time in times:

                    slot = f"{date.isoformat()}T{time}"

                    cursor.execute("""
                        INSERT OR IGNORE INTO slots
                        VALUES (?, ?, ?)
                    """, (
                        service_id,
                        slot,
                        blocked
                    ))

        # ==============================
        # Update existing weekend slots
        # ==============================

        cursor.execute("""
            UPDATE slots
            SET blocked = 1
            WHERE strftime('%w', datetime) IN ('5', '6')
        """)

        # ==============================
        # Add sample appointment
        # ==============================

        if first_run:

            sample_day = today + timedelta(days=1)

            # Skip Friday and Saturday
            while sample_day.weekday() in (4, 5):

                sample_day += timedelta(days=1)

            sample_slot = (
                f"{sample_day.isoformat()}T10:00"
            )

            cursor.execute("""
                INSERT INTO appointments
                (customer_id, service_id, datetime)
                VALUES (?, ?, ?)
            """, (
                1,
                1,
                sample_slot
            ))

        # Save database changes
        conn.commit()

        print("Database created successfully!")
        print("Friday and Saturday are unavailable.")
        print("Appointment schedule updated!")

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# =====================================
# Run database initialization
# =====================================

if __name__ == "__main__":

    init_db()
