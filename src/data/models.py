#Classes to represent tables within the db
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, time


class Artist(ABC):
    #Abstract Base Class for two different types of artists, bands and solo artists
    def __init__(self, artist_id, artist_name):
        #Protected properties
        self._artist_id = artist_id
        self._artist_name = artist_name

        self._users = field(default_factory=list)

    @property
    def artist_id(self):
        return self._artist_id

    @property
    def artist_name(self):
        return self._artist_name

    @property
    def users(self):
        return self._users

    def add_user(self, user):
        self._users.append(user)

    @abstractmethod
    def artist_type(self):
        "Return the name for the type of artist"

class Band(Artist):
    def __init__(self, band_id, band_name, no_members):
        super().__init__(band_id, band_name)
        self.no_members = no_members

    def artist_type(self):
        return "Band"

class SoloArtist(Artist):
    def __init__(self, solo_artist_id, solo_artist_name):
        super().__init__(solo_artist_id, solo_artist_name)

    def artist_type(self):
        return "Solo Artist"
    

@dataclass
class Venue:
    venue_id: int
    venue_name: str
    capacity: int
    lat_coord: float
    long_coord: float

    users: list = field(default_factory=list)

    def add_user(self, user):
        self.users.append(user)


@dataclass
class User:
    user_id: int
    username: str
    password_hash: int
    salt: str


@dataclass
class Event:
    event_id: int
    venue_id: int
    event_date: date
    door_time: time

    artists: list = field(default_factory=list)

    def add_artist(self, artist):
        self.artists.append(artist)

    def remove_artist(self, artist):
        try:
            self.artists.remove(artist)
        except:
            raise "Artist not in event"

