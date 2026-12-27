#Repositories to read and write objects in database
#All values are passed as parameters (?) not strings to avoid SQL injection

from abc import ABC, abstractmethod
from datetime import date
from models import Band, SoloArtist, Venue, User, Event
from database import DatabaseManager

class BaseRepository(ABC):
    TABLE = ""
    PRIMARY_KEY = ""

    def __init__(self, db:DatabaseManager):
        self._db = db

    def _select_sql(self):
        return f"SELECT * FROM {self.TABLE}"

    def _pk_column(self):
        return self.PRIMARY_KEY

    @abstractmethod
    def _to_model(self, row):
        "Converts sqlite3.row into object from models"

    def get_all(self): # Fetches all table rows and returns each as a model object
        rows = self._db.fetch_all(
            f"{self._select_sql()} ORDER BY {self._pk_column()}")
        return [self._to_model(r) for r in rows]

    def get_by_id(self, record_id):
        row = self._db.fetch_one(
            f"{self._select_sql()} WHERE {self._pk_column} = ?"
            (record_id,))
        return self._to_model(row) if row else None

    def count(self):
        return self._db.fetch_one(f"SELECT COUNT(*) AS n FROM {self.TABLE}")["n"]
    