import sqlalchemy
import sqlalchemy.orm as orm
from sqlalchemy import insert

class Base(orm.DeclarativeBase, orm.MappedAsDataclass):
    pass

class Artist(Base):
    """
    Description:
        SQL alchemy class representing the Artist table in the database
    """
    __tablename__ = "artist"
    #fields in the table
    artist_id: orm.Mapped[int] = orm.mapped_column(
        init=False,
        primary_key=True,
        repr=False
    )
    name: orm.Mapped[str] = orm.mapped_column()

    songs: orm.Mapped[list['Song']] = orm.relationship(


        default_factory=list,
        secondary='song_artist',
        back_populates="artists", #linking the Artist table with the Song_Artist table


        repr=False
    )


class Song(Base):
    """
    Description:
        SQL alchemy class representing the Song table in the database
    """
    __tablename__ = "song"
    #fields in the table
    song_id: orm.Mapped[int] = orm.mapped_column(
        init=False,
        primary_key=True,
        repr=False
    )
    name: orm.Mapped[str] = orm.mapped_column()
    duration: orm.Mapped[int] = orm.mapped_column()
    release_year: orm.Mapped[str] = orm.mapped_column()
    spotify_id: orm.Mapped[str] = orm.mapped_column()

    genres: orm.Mapped[list['Genre']] = orm.relationship(


        default_factory=list,
        secondary='song_genre',
        back_populates="songs", #linking the Song table with the Song_Genre table


        repr=False
    )

    artists: orm.Mapped[list['Artist']] = orm.relationship(


        default_factory=list,
        secondary='song_artist',
        back_populates="songs", #linking the Song table with the Song_Artist table


        repr=False
    )

class Genre(Base):
    """
    Description:
        SQL alchemy class representing the Genre table in the database
    """
    __tablename__ = "genre"
    #fields in the table
    genre_id: orm.Mapped[int] = orm.mapped_column(
        init=False,
        primary_key=True,
        repr=False
    )
    name: orm.Mapped[str] = orm.mapped_column()

    songs: orm.Mapped[list['Song']] = orm.relationship(


        default_factory=list,
        secondary='song_genre',
        back_populates="genres", #linking the Genre table with the Song_Genre table


        repr=False
    )


class Song_Genre(Base):
    """
    Description:
        SQL alchemy class representing the Song_Genre table in the database
    """
    __tablename__ = "song_genre"

    #fields in the table
    song_id: orm.Mapped[int] = orm.mapped_column(
        sqlalchemy.ForeignKey('song.song_id'),
        primary_key=True
    )
    genre_id: orm.Mapped[int] = orm.mapped_column(
        sqlalchemy.ForeignKey('genre.genre_id'),
        primary_key=True
    )

class Song_Artist(Base):
    """
    Description:
        SQL alchemy class representing the Song_Artist table in the database
    """
    __tablename__ = "song_artist"

    #fields in the table
    song_id: orm.Mapped[int] = orm.mapped_column(
        sqlalchemy.ForeignKey('song.song_id'),
        primary_key=True
    )
    artist_id: orm.Mapped[int] = orm.mapped_column(
        sqlalchemy.ForeignKey('artist.artist_id'),
        primary_key=True
    )
    album: orm.Mapped[str] = orm.mapped_column()

engine = sqlalchemy.create_engine("sqlite+pysqlite:///pupils.sqlite", echo=False)

Base.metadata.create_all(engine)

def reset_database():
    """
    Description:
        Drops all tables and recreates them from ORM models.
    """
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def populate_database(song_names, song_artists, song_duration, song_release_dates, song_albums, song_genres, song_ids):
    """
    Description:
        Adds all the values for each table in the database
    Parameters:
        song_names: list
        song_artists: list
        song_duration: list
        song_release_dates: list
        song_albums: list
        song_genres: list
        song_ids: list
    """
    db_song_artists = []
    db_song_genres = []
    #creation of two 2D lists
    song_artist_match = [[] for _ in range(len(song_names))]
    song_genre_match = [[] for _ in range(len(song_names))]


    for artists in song_artists:
        for artist in artists:
            if artist not in db_song_artists:
                db_song_artists.append(artist) #stores a list of all the artist names with no repeating values

    for genres in song_genres:
        for genre in genres:
            if genre not in db_song_genres:
                db_song_genres.append(genre) #stores a list of all the genre names with no repeating values

    for i in range(len(song_names)):
        for artist in song_artists[i]:
            song_artist_match[i].append(db_song_artists.index(artist) + 1) #adds the ids in the Artist table of the artists of a song to the index position in song_artist_match
                                                                           #that matches the index of the relevant song in song_names

    for i in range(len(song_names)):
        unique_genres = list(set(song_genres[i]))
        for genre in unique_genres:
            song_genre_match[i].append(db_song_genres.index(genre) + 1) #adds the ids in the Genre table of the genres of a song to the index position in song_genre_match
                                                                        #that matches the index of the relevant song in song_names

    # --- INSERT INTO DB ---
    with orm.Session(engine) as session:

        for i in range(len(song_names)): #adds the information for each field into the Song table
            session.execute(
                insert(Song),
                {
                    "song_id": i + 1, #each songs id is just the order in which they appear in the list song_names. The songs appear in the same order in all the lists,
                                      #which is why I can iterate through each list in this way
                    "name": song_names[i],
                    "duration": song_duration[i],
                    "release_year": song_release_dates[i],
                    "spotify_id": song_ids[i]
                },
            )

        for i, artist in enumerate(db_song_artists):#adds the information for each field into the Artist table
            session.execute(
                insert(Artist),
                {"artist_id": i + 1, "name": artist},
            )

        for i, genre in enumerate(db_song_genres): #adds the information for each field into the Genre table
            session.execute(
                insert(Genre),
                {"genre_id": i + 1, "name": genre},
            )

        for i in range(len(song_names)):
            for artist_id in song_artist_match[i]: #adds the information for each field into the Song_Artist table
                session.execute(
                    insert(Song_Artist),
                    {
                        "song_id": i + 1,
                        "artist_id": artist_id, #the index position for the artist ids of a song in song_artist_match matches the index position in all the other lists for the song information
                        "album": song_albums[i], #creates one row in the table for each artist_id of a song
                    },
                )

        for i in range(len(song_names)):
            for genre_id in song_genre_match[i]:#adds the information for each field into the Song_Genre table
                session.execute(
                    insert(Song_Genre),
                    {"song_id": i + 1, "genre_id": genre_id}, #creates one row in the table for each genre_id of a song
                    # the index position for the genre ids of a song in song_genre_match matches the index position in all the other lists for the same song information
                )

        session.commit()