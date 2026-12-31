#Repositories to read and write objects in database
#All values supplied at run time are passed as parameters (?) not strings to avoid SQL injection

from abc import ABC, abstractmethod
from datetime import date
from models import Band, SoloArtist, Venue, User, Event, Artist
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

class UserRepository(BaseRepository):
    TABLE, PRIMARY_KEY = "User", "user_id"

    def _to_model(self, row):
        return User(row["user_id"], row["username"], row["password_hash"], row["salt"])

    def add(self, username, hash, salt): #Adds new user to database
        return self._db.execute("INSERT INTO User (username, password_hash, salt) VALUES (?,?,?)", (username, hash, salt))

class ArtistRepository(BaseRepository):
    TABLE, PRIMARY_KEY = "Artist", "artist_id"

    def _to_model(self, row):
        if row["no_members"] == 1:
            artist = SoloArtist(row["artist_id"], row["artist_name"])
        else:
            artist = Band(row["artist_id"], row["artist_name"], row["no_members"])

        users = self.find_users(artist)
        for u in users:
            artist.add_user(u)

        return artist

    def add(self, name, no_of_members): #Adds a new artist to database
        return self._db.execute("INSERT INTO Artist (artist_name, no_members) VALUES (?, ?)", (name, no_of_members))

    def find_users(self, artist:Artist): #Finds all users already linked to artist in database
        user_rows = self._db.fetch_all("""
            SELECT au.user_id, u.username, u.password_hash, u.salt
            FROM ArtistUser AS au
            INNER JOIN User AS u ON u.user_id = au.user_id
            WHERE au.artist_id = ?
            ORDER BY u.username
        """, (artist.artist_id,))

        return [UserRepository(self._db)._to_model(row) for row in user_rows]

    def add_user(self, artist:Artist, user:User): #Adds a new user linked to an artist in database
        return self._db.execute("INSERT INTO ArtistUser (artist_id, user_id) VALUES (?, ?)", (artist.artist_id, user.user_id))

class VenueRepository(BaseRepository):
    TABLE, PRIMARY_KEY = "Venue", "venue_id"

    def _to_model(self, row):
        venue = Venue(row["venue_id"], row["venue_name"], row["capacity"], row["lat_coord"], row["long_coord"], self.find_users(row))

        users = self.find_users(venue)
        for u in users:
            venue.add_user(u)

        return venue
        
    def add(self, name, capacity, lat_coord, long_coord): # Adds a new venue to database
        return self._db.execute("INSERT INTO Venue (venue_name, capacity, lat_coord, long_coord) VALUES (?, ?, ?, ?)", (name, capacity, lat_coord, long_coord))

    def find_users(self, venue:Venue): #Finds all users already linked in database
        user_rows = self._db.fetch_all("""
            SELECT vu.user_id, u.username, u.password_hash, u.salt
            FROM VenueUser AS vu
            INNER JOIN User AS u ON u.user_id = vu.user_id
            WHERE vu.venue_id = ?
            ORDER BY u.username
        """, (venue.venue_id,))

        return [UserRepository(self._db)._to_model(row) for row in user_rows]

    def add_user(self, venue:Venue, user:User): #Add user link in database
        return self._db.execute("INSERT INTO VenueUser (venue_id, user_id) VALUES (?, ?)", (venue.venue_id, user.user_id))

class EventRepository(BaseRepository):
    TABLE, PRIMARY_KEY = "Event", "event_id"

    def _to_model(self, row):
        event = Event(row["event_id"], row["venue_id"], row["event_date"], row["door_time"])

        artists = self.find_artists(event)
        for a in artists:
            event.add_artist(a)

        return event

    def add(self, venue_id, event_date, door_time):
        return self._db.execute("INSERT INTO Event (venue_id, event_date, door_time) VALUES (?, ?, ?)", (venue_id, event_date, door_time))
    
    def find_artists(self, event:Event):
        artist_rows = self._db.fetch_all("""
            SELECT ea.user_id, a.artist_name, a.no_members
            FROM EventArtist AS ea
            INNER JOIN Artist AS a ON a.artist_id = ea.artist_id
            WHERE ea.event_id = ?
            ORDER BY u.username
        """, (event.event_id,))

        return [ArtistRepository(self._db)._to_model(row) for row in artist_rows]

    def add_artist(self, event:Event, artist:Artist): #Adds artist link in database
        return self._db.execute("INSERT INTO EventArtist (event_id, artist_id) VALUES (?, ?)", (event.event_id, artist.artist_id))

    def remove_artist(self, event:Event, artist:Artist):
        return self._db.execute("DELETE FROM EventArtist WHERE event_id = ? AND artist_id = ?", (event.event_id, artist.artist_id))