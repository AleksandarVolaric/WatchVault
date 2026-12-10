import sqlite3

def get_connection():
    connection = sqlite3.connect("watchvault.db")
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def init_db():
    with open("schema.sql", "r", encoding="utf-8") as file:
        schema = file.read()
    with get_connection() as connection:
        connection.executescript(schema)


def add_title(tmdb_id, title, media_type, release_year):
    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO titles(tmdb_id, title, media_type, release_year)
                VALUES (?, ?, ?, ?)
                """,
                (tmdb_id, title, media_type, release_year),
            )
        return True
    
    except sqlite3.IntegrityError:
        return False


def add_title_with_genres(tmdb_id, title, media_type, release_year, genres):
    try:
        with get_connection() as connection:
            insert_cursor = connection.execute(
                """
                INSERT INTO titles(tmdb_id, title, media_type, release_year)
                VALUES (?, ?, ?, ?)
                """,
                (tmdb_id, title, media_type, release_year),
            )
            title_id = insert_cursor.lastrowid

            for genre in genres:
                genre_tmdb_id = genre["id"]
                genre_name = genre["name"]

                connection.execute(
                    """
                    INSERT INTO genres(tmdb_id, name)
                    VALUES (?, ?)
                    ON CONFLICT(tmdb_id) DO UPDATE SET
                        name = excluded.name
                    """,
                    (genre_tmdb_id, genre_name)
                )

                cursor = connection.execute(
                    """
                    SELECT id
                    FROM genres
                    WHERE tmdb_id = ?
                    """,
                    (genre_tmdb_id,)
                )
                genre_id = cursor.fetchone()[0]

                connection.execute(
                    """
                    INSERT INTO title_genres(title_id, genre_id)
                    VALUES (?, ?)
                    """,
                    (title_id, genre_id)
                )
        return True

    except sqlite3.Error:
        return False


def get_all_titles():
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT 
                id, 
                tmdb_id, 
                title, 
                media_type, 
                release_year, 
                status, 
                favorite, 
                personal_rating
            FROM titles
            ORDER BY title
            """
        )
        rows = cursor.fetchall()
        return rows



def update_status(title_id, status):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE titles
            SET status = ?
            WHERE id = ?
            """,
            (status, title_id)
        )


def update_status_and_rating(title_id, status):
    try:
        with get_connection() as connection:
            connection.execute(
                """
                UPDATE titles
                SET status = ?,
                    personal_rating = CASE
                        WHEN ? IN ('plan_to_watch', 'watching') THEN NULL
                        ELSE personal_rating
                    END
                WHERE id = ?
                """,
                (status, status, title_id)
            )
        return True

    except sqlite3.Error:
        return False


def update_favorite(title_id, favorite):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE titles
            SET favorite = ?
            WHERE id = ?
            """,
            (favorite, title_id)
        )


def update_rating(title_id, rating):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE titles
            SET personal_rating = ?
            WHERE id = ?
            """,
            (rating, title_id)
        )


def add_genre(tmdb_id, name):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO genres (tmdb_id, name)
            VALUES (?, ?)
            """,
            (tmdb_id, name)
        )


def get_genre_id(tmdb_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT id
            FROM genres
            WHERE tmdb_id = ?
            """,
            (tmdb_id,)
        )
        row = cursor.fetchone()
        return row[0]


def add_title_genre(title_id, genre_id):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO title_genres (title_id, genre_id)
            VALUES (?, ?)
            """,
            (title_id, genre_id)
        )


def get_title_id(tmdb_id, media_type):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT id
            FROM titles
            WHERE tmdb_id = ?
            and media_type = ?
            """,
            (tmdb_id, media_type)
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return row[0]


def get_title_genres(title_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT genres.name
            FROM title_genres
            JOIN genres
                ON title_genres.genre_id = genres.id
            WHERE title_genres.title_id = ?
            """,
            (title_id,)
        )
        rows = cursor.fetchall()

        genre_names = []
        for row in rows:
            genre_names.append(row[0])

        return genre_names


def get_title_genres_for_export(title_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT genres.tmdb_id,
                genres.name
            FROM title_genres
            JOIN genres
                ON title_genres.genre_id = genres.id
            WHERE title_genres.title_id = ?
            """,
            (title_id,)
        )
        rows = cursor.fetchall()
        return rows


def get_all_genres():
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT id, name
            FROM genres
            ORDER BY name
            """
        )
        rows = cursor.fetchall()
        return rows


def get_titles_by_genre(genre_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT
                titles.id,
                titles.title,
                titles.media_type,
                titles.release_year,
                titles.status,
                titles.favorite,
                titles.personal_rating
            FROM titles
            JOIN title_genres
                ON titles.id = title_genres.title_id
            WHERE title_genres.genre_id = ?
            """,
            (genre_id,)
        )
        rows = cursor.fetchall()
        return rows


def _title_is_tv(connection, title_id):
    cursor = connection.execute(
        "SELECT media_type FROM titles WHERE id = ?",
        (title_id,),
    )
    row = cursor.fetchone()
    return row is not None and row[0] == "tv"


def set_series_progress(title_id, season, episode):
    with get_connection() as connection:
        if not _title_is_tv(connection, title_id):
            raise sqlite3.IntegrityError("Series progress requires an existing TV title")

        if type(season) is not int or season <= 0:
            raise sqlite3.IntegrityError("Season must be a positive integer")
        if type(episode) is not int or episode <= 0:
            raise sqlite3.IntegrityError("Episode must be a positive integer")

        connection.execute(
            """
            INSERT INTO series_progress (
                title_id,
                current_season,
                current_episode
            )
            VALUES (?, ?, ?)
            ON CONFLICT(title_id) DO UPDATE SET
                current_season = excluded.current_season,
                current_episode = excluded.current_episode
            """,
            (title_id, season, episode)
        )


def update_series_progress_and_tracking(title_id, season, episode):
    try:
        with get_connection() as connection:
            if not _title_is_tv(connection, title_id):
                return False

            if type(season) is not int or season <= 0:
                return False
            if type(episode) is not int or episode <= 0:
                return False

            connection.execute(
                """
                INSERT INTO series_progress (
                    title_id,
                    current_season,
                    current_episode
                )
                VALUES (?, ?, ?)
                ON CONFLICT(title_id) DO UPDATE SET
                    current_season = excluded.current_season,
                    current_episode = excluded.current_episode
                """,
                (title_id, season, episode)
            )

            connection.execute(
                """
                UPDATE titles
                SET status = 'watching',
                    personal_rating = NULL
                WHERE id = ?
                """,
                (title_id,)
            )
        return True

    except sqlite3.Error:
        return False


def complete_series(title_id, season=None, episode=None):
    if (season is None) != (episode is None):
        return False
    if season is not None:
        if type(season) is not int or season <= 0:
            return False
        if type(episode) is not int or episode <= 0:
            return False

    try:
        with get_connection() as connection:
            if not _title_is_tv(connection, title_id):
                return False

            if season is not None:
                connection.execute(
                    """
                    INSERT INTO series_progress (
                        title_id,
                        current_season,
                        current_episode
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(title_id) DO UPDATE SET
                        current_season = excluded.current_season,
                        current_episode = excluded.current_episode
                    """,
                    (title_id, season, episode)
                )

            connection.execute(
                """
                UPDATE titles
                SET status = 'completed'
                WHERE id = ?
                """,
                (title_id,)
            )
        return True

    except sqlite3.Error:
        return False


def get_series_progress(title_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT current_season, current_episode
            FROM series_progress
            WHERE title_id = ?
            """,
            (title_id,)
        )
        row = cursor.fetchone()
        return row


def search_library(search_text):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT
                id,
                tmdb_id,
                title,
                media_type,
                release_year,
                status,
                favorite,
                personal_rating
            FROM titles
            WHERE title LIKE ?
            ORDER BY title
            """,
            (f"%{search_text}%",)
        )
        rows = cursor.fetchall()
        return rows


def get_titles_by_status(status):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT
                id,
                tmdb_id,
                title,
                media_type,
                release_year,
                status,
                favorite,
                personal_rating
            FROM titles
            WHERE status = ?
            ORDER BY title
            """,
            (status,)
        )
        rows = cursor.fetchall()
        return rows


def get_favorite_titles():
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT
                id,
                tmdb_id,
                title,
                media_type,
                release_year,
                status,
                favorite,
                personal_rating
            FROM titles
            WHERE favorite = 1
            ORDER BY title
            """
        )
        rows = cursor.fetchall()
        return rows


def get_titles_by_media_type(media_type):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT
                id,
                tmdb_id,
                title,
                media_type,
                release_year,
                status,
                favorite,
                personal_rating
            FROM titles
            WHERE media_type = ?
            ORDER BY title
            """,
            (media_type,)
        )
        rows = cursor.fetchall()
        return rows


def refresh_title_metadata(title_id, title, release_year, genres):
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE titles
            SET title = ?,
                release_year = ?
            WHERE id = ?
            """,
            (title, release_year, title_id)
        )

        connection.execute(
            """
            DELETE FROM title_genres
            WHERE title_id = ?
            """,
            (title_id,)
        )

        for genre in genres:
            genre_tmdb_id = genre["id"]
            genre_name = genre["name"]
            connection.execute(
                """
                INSERT INTO genres(tmdb_id, name)
                VALUES (?, ?)
                ON CONFLICT(tmdb_id) DO UPDATE SET
                    name = excluded.name
                """,
                (genre_tmdb_id, genre_name)
            )

            cursor = connection.execute(
                """
                SELECT id
                FROM genres
                WHERE tmdb_id = ?
                """,
                (genre_tmdb_id,)
            )

            row = cursor.fetchone()
            genre_id = row[0]

            connection.execute(
                """
                INSERT INTO title_genres(title_id, genre_id)
                VALUES (?, ?)
                """,
                (title_id, genre_id)
            )


def restore_library(titles):
    with get_connection() as connection:
        for title_data in titles:
            tmdb_id = title_data.get("tmdb_id")
            media_type = title_data.get("media_type")
            title = title_data.get("title")
            release_year = title_data.get("release_year")
            status = title_data.get("status")
            favorite = title_data.get("favorite")
            personal_rating = title_data.get("personal_rating")

            cursor = connection.execute(
                """
                SELECT id
                FROM titles
                WHERE tmdb_id = ?
                AND media_type = ?
                """,
                (tmdb_id, media_type)
            )
            row = cursor.fetchone()

            if row is None:
                insert_cursor = connection.execute(
                    """
                    INSERT INTO titles (
                        tmdb_id,
                        title,
                        media_type,
                        release_year,
                        status,
                        favorite,
                        personal_rating
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tmdb_id,
                        title,
                        media_type,
                        release_year,
                        status,
                        favorite,
                        personal_rating,
                    )
                )
                title_id = insert_cursor.lastrowid

            else:
                connection.execute(
                    """
                    UPDATE titles
                    SET title = ?,
                        release_year = ?,
                        status = ?,
                        favorite = ?,
                        personal_rating = ?
                    WHERE id = ?
                    """,
                    (
                        title,
                        release_year,
                        status,
                        favorite,
                        personal_rating,
                        row[0],
                    )
                )
                title_id = row[0]

            genres = title_data.get("genres")
            connection.execute(
                """
                DELETE FROM title_genres
                WHERE title_id = ?
                """,
                (title_id,)
            )
            for genre_data in genres:
                genre_tmdb_id = genre_data.get("tmdb_id")
                genre_name = genre_data.get("name")

                connection.execute(
                    """
                    INSERT INTO genres (tmdb_id, name)
                    VALUES (?, ?)
                    ON CONFLICT(tmdb_id) DO UPDATE SET
                        name = excluded.name
                    """,
                    (genre_tmdb_id, genre_name)
                )

                cursor = connection.execute(
                    """
                    SELECT id
                    FROM genres
                    WHERE tmdb_id = ?
                    """,
                    (genre_tmdb_id,)
                )
                row = cursor.fetchone()
                genre_id = row[0]

                connection.execute(
                    """
                    INSERT INTO title_genres (
                        title_id,
                        genre_id
                    )
                    VALUES (?, ?)
                    """,
                    (title_id, genre_id)
                )

            progress = title_data.get("progress")

            if progress is None:
                connection.execute(
                    """
                    DELETE FROM series_progress
                    WHERE title_id = ?
                    """,
                    (title_id,)
                )

            else:
                season = progress.get("season")
                episode = progress.get("episode")

                connection.execute(
                    """
                    INSERT INTO series_progress (
                        title_id,
                        current_season,
                        current_episode
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(title_id) DO UPDATE SET
                        current_season = excluded.current_season,
                        current_episode = excluded.current_episode
                    """,
                    (title_id, season, episode)
                )