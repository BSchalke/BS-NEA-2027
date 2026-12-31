import sqlite3
from pathlib import Path
from contextlib import contextmanager

#Sets the relative path of the database
DATA_DIR = Path(__file__).parent
DB_PATH = DATA_DIR / "gig_organiser.db"

#SQL commands to create database tables if they do not already exist
SQL_SCHEMA = [
'''
CREATE TABLE IF NOT EXISTS Artist (
    artist_id INTEGER PRIMARY KEY AUTOINCREMENT, 
    artist_name text NOT NULL, 
    no_members INT NOT NULL CHECK (no_members >= 1)
);
''',
'''
CREATE TABLE IF NOT EXISTS User (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username text NOT NULL UNIQUE,
    password_hash INT NOT NULL,
    salt text NOT NULL
);
''',
'''
CREATE TABLE IF NOT EXISTS Venue (
    venue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_name text NOT NULL,
    capacity INT NOT NULL,
    lat_coord REAL NOT NULL,
    long_coord REAL NOT NULL
);
''',
'''
CREATE TABLE IF NOT EXISTS ArtistUser (
    artist_id INT NOT NULL,
    user_id INT NOT NULL,
    FOREIGN KEY (artist_id) REFERENCES Artist (artist_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (user_id) REFERENCES User (user_id) ON DELETE CASCADE ON UPDATE CASCADE
);
''',
'''
CREATE TABLE IF NOT EXISTS VenueUser (
    venue_id INT NOT NULL,
    user_id INT NOT NULL,
    FOREIGN KEY (venue_id) REFERENCES Venue (venue_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (user_id) REFERENCES User (user_id) ON DELETE CASCADE ON UPDATE CASCADE
);
''',
'''
CREATE TABLE IF NOT EXISTS Event (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_id INT NOT NULL,
    event_date text NOT NULL,
    door_time text NOT NULL,
    FOREIGN KEY (venue_id) REFERENCES Venue (venue_id) ON DELETE CASCADE ON UPDATE CASCADE
);
''',
'''
CREATE TABLE IF NOT EXISTS EventArtist (
    artist_id INT NOT NULL,
    event_id INT NOT NULL,
    FOREIGN KEY (artist_id) REFERENCES Artist (artist_id) ON DELETE CASCADE ON UPDATE CASCADE
    FOREIGN KEY (event_id) REFERENCES Event (event_id) ON DELETE CASCADE ON UPDATE CASCADE
);
''']

class DatabaseManager:

    def __init__(self, db_path=DB_PATH):
        self._db_path = Path(db_path)
        self._connection = sqlite3.connect(self._db_path)

        #Queries return as dict instead of tuple
        self._connection.row_factory = sqlite3.Row

        #Enable foreign keys and REFERENCES
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._in_transaction = False

    def load_database(self): #Creates db and tables that do not already exist
        for table in SQL_SCHEMA:
            self._connection.execute(table)

        self._connection.commit()

    def is_empty(self, table): #Returns true if a given table is empty
        row = self.fetch_one("SELECT COUNT(*) AS n FROM ?", table)
        return row["n"] == 0

    def reset(self): #Resets whole db by dropping every table and recreating it
        #Finds every table name
        tables = self.fetch_all("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        """)

        self._connection.execute("PRAGMA foreign_keys = OFF")
        for row in tables:
            self._connection.execute("DROP TABLE IF EXISTS ?", row["name"])

        self._connection.commit()
        self._connection.execute("PRAGMA foreign_keys = ON")
        self.load_database()

    def fetch_all(self, sql, *params): #Returns list of Row objects
        return self._connection.execute(sql, params).fetchall()

    def fetch_one(self, sql, *params): #Returns the first row
        return self._connection.execute(sql, params).fetchone()

    def execute(self, sql, *params): #For update queries, returns lastrowid (the row id of the last inserted row)
        cursor = self._connection.execute(sql, params)
        if not self._in_transaction:
            self._connection.commit()
        return cursor.lastrowid

    @contextmanager
    def transaction(self): #Groups statements into one atomic transaction
        #In the case of an error, all updates are rolled back so no half-updates left

        self._in_transaction = True
        try:
            yield self
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
        finally:
            self._in_transaction = False

    def close(self):
        self._connection.close()

    
