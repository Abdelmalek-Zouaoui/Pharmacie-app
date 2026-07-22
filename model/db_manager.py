import sqlite3
import os

class DBManager:
    def __init__(self, db_name="database/pharmacy.db"):
        os.makedirs(os.path.dirname(db_name), exist_ok=True)
        self.conn   = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self._migrate_role_constraint()   # safe migration for existing databases

    def create_tables(self):
        # Users table — role allows all staff types
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT    UNIQUE NOT NULL,
                password BLOB    NOT NULL,
                role     TEXT    CHECK(role IN ('admin','employee','pharmacist','cashier')) NOT NULL,
                full_name TEXT   DEFAULT '',
                phone     TEXT   DEFAULT '',
                notes     TEXT   DEFAULT ''
            )
        ''')

        # Medicines table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS medicines (
                med_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode      TEXT    UNIQUE,
                name         TEXT    NOT NULL,
                generic_name TEXT,
                price        REAL    NOT NULL,
                quantity     INTEGER NOT NULL,
                expiry_date  DATE    NOT NULL,
                min_stock    INTEGER DEFAULT 5,
                image_path   TEXT    DEFAULT 'assets/medicines/default.png'
            )
        ''')

        # Sales tables
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales (
                sale_id      INTEGER  PRIMARY KEY AUTOINCREMENT,
                sale_date    DATETIME DEFAULT CURRENT_TIMESTAMP,
                total_amount REAL     NOT NULL,
                user_id      INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sale_items (
                item_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id    INTEGER,
                med_id     INTEGER,
                quantity   INTEGER NOT NULL,
                unit_price REAL    NOT NULL,
                FOREIGN KEY (sale_id) REFERENCES sales (sale_id),
                FOREIGN KEY (med_id)  REFERENCES medicines (med_id)
            )
        ''')

        # App-wide key/value settings table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT ''
            )
        ''')

        # Attendance tracking table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id        INTEGER NOT NULL,
                date           TEXT    NOT NULL,
                check_in_time  TEXT    DEFAULT NULL,
                check_out_time TEXT    DEFAULT NULL,
                status         TEXT    NOT NULL
                               CHECK(status IN ('Present','Late','Absent'))
                               DEFAULT 'Present',
                notes          TEXT    DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE
            )
        ''')
        self.conn.commit()
        self._migrate_settings_defaults()
        self._migrate_new_tables()

    def _migrate_new_tables(self):
        """Add new tables introduced after initial release. Safe to call every startup."""
        new_tables = [
            # Customer records linked to sales
            """CREATE TABLE IF NOT EXISTS customers (
                customer_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT    NOT NULL,
                phone        TEXT    DEFAULT '',
                email        TEXT    DEFAULT '',
                address      TEXT    DEFAULT '',
                notes        TEXT    DEFAULT '',
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )""",
            # Link sales to customers (optional)
            """CREATE TABLE IF NOT EXISTS sale_customers (
                sale_id     INTEGER PRIMARY KEY,
                customer_id INTEGER,
                FOREIGN KEY (sale_id)     REFERENCES sales(sale_id)     ON DELETE CASCADE,
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
            )""",
            # Expiry disposal / write-off log
            """CREATE TABLE IF NOT EXISTS disposal_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode     TEXT    NOT NULL,
                name        TEXT    NOT NULL,
                quantity    INTEGER NOT NULL,
                reason      TEXT    DEFAULT 'Expired',
                disposed_by INTEGER,
                disposed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                notes       TEXT    DEFAULT '',
                FOREIGN KEY (disposed_by) REFERENCES users(user_id)
            )""",
        ]
        for sql in new_tables:
            try:
                self.cursor.execute(sql)
            except Exception as e:
                print(f"[DB] _migrate_new_tables: {e}")
        self.conn.commit()

    def _migrate_settings_defaults(self):
        """
        Insert default settings rows that must always exist.
        Uses INSERT OR IGNORE so existing user values are never overwritten.
        Safe to call on every startup.
        """
        defaults = [
            ("app_name",     "ZOUAOUI TECH PHARMA"),
            ("app_subtitle", "Pharmacie — Algeria"),
            ("app_address",  ""),
            ("app_phone",    ""),
            ("theme",        "dark"),
            ("language",     "en"),
        ]
        try:
            self.cursor.executemany(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                defaults
            )
            self.conn.commit()
        except Exception as e:
            print(f"[DB] settings defaults migration skipped: {e}")

    def get_setting(self, key: str, default: str = "") -> str:
        """Fetch a single value from the settings table."""
        try:
            row = self.cursor.execute(
                "SELECT value FROM settings WHERE key = ?", (key,)
            ).fetchone()
            return row[0] if row else default
        except Exception:
            return default

    def set_setting(self, key: str, value: str) -> bool:
        """Upsert a value in the settings table."""
        try:
            self.cursor.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?)"
                " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value)
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"[DB] set_setting error: {e}")
            return False

    def _migrate_role_constraint(self):
        """
        SQLite cannot ALTER a CHECK constraint on an existing table.
        If the users table still has the old constraint
        (role IN ('admin','employee')), recreate it with the full set of roles.

        This migration is safe to run on every startup — it checks first and
        does nothing if the constraint is already correct.
        """
        try:
            # Read the CREATE statement stored in sqlite_master
            row = self.cursor.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
            ).fetchone()

            if not row:
                return   # table doesn't exist yet — create_tables will handle it

            create_sql = row[0] or ""

            # Only migrate if the old narrow constraint is present
            if "'pharmacist'" in create_sql:
                return   # already up to date

            # ── Recreate users with the expanded constraint ──────────────
            self.cursor.executescript("""
                PRAGMA foreign_keys = OFF;

                -- Step 1: rename the old table
                ALTER TABLE users RENAME TO users_old;

                -- Step 2: create the new table with the full role list
                CREATE TABLE users (
                    user_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                    username  TEXT    UNIQUE NOT NULL,
                    password  BLOB    NOT NULL,
                    role      TEXT    CHECK(role IN ('admin','employee','pharmacist','cashier')) NOT NULL,
                    full_name TEXT    DEFAULT '',
                    phone     TEXT    DEFAULT '',
                    notes     TEXT    DEFAULT ''
                );

                -- Step 3: copy all existing rows — handle old tables that
                --          may not have full_name / phone / notes columns yet
                INSERT INTO users (user_id, username, password, role)
                SELECT
                    user_id,
                    username,
                    password,
                    CASE
                        WHEN role IN ('admin','employee','pharmacist','cashier') THEN role
                        ELSE 'employee'
                    END
                FROM users_old;

                -- Step 4: drop the old table
                DROP TABLE users_old;

                PRAGMA foreign_keys = ON;
            """)
            self.conn.commit()
            print("[DB] Migration complete: role constraint expanded.")

        except Exception as e:
            print(f"[DB] Migration skipped or failed: {e}")

    # ── Generic query helpers ────────────────────────────────────────────

    def _safe_add_column(self, table: str, column: str, typedef: str) -> bool:
        """
        Add a column to *table* only if it doesn't already exist.
        SQLite raises OperationalError('duplicate column name: X') when the
        column is already present — this is silently ignored.
        Any other error is still printed so real problems are visible.
        """
        try:
            self.cursor.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {typedef}"
            )
            self.conn.commit()
            return True
        except sqlite3.OperationalError as e:
            # 'duplicate column name' is the only expected error here
            if "duplicate column" in str(e).lower():
                return False   # silent — column already exists, nothing to do
            # Any other OperationalError (e.g. table missing) is a real problem
            print(f"[DB] _safe_add_column({table}.{column}): {e}")
            return False
        except Exception as e:
            print(f"[DB] _safe_add_column({table}.{column}) unexpected: {e}")
            return False

    def execute_query(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Database Error: {e}")
            return False

    def fetch_all(self, query, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def fetch_one(self, query, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchone()