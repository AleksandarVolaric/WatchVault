# WatchVault

WatchVault is a Python command-line learning project for searching movies and TV series with the TMDB API and managing a personal library in a local SQLite database.

**Current version: v0.7.0**

The main learning focus of v0.7.0 is **local library searching and filtering, reusable display logic, SQL `LIKE`, `WHERE`, and `ORDER BY`, and reducing duplicated Python code**.

## Features

### TMDB Search

- Search for movies and TV series through TMDB.
- Display numbered search results with title, year, and media type.
- Select a result and request detailed information using its TMDB ID.
- Display genres, TMDB rating, overview, runtime for movies, and season count for series.
- Handle missing dates, empty results, timeouts, network errors, and HTTP/API errors.

### Local Library

- Save selected titles to a persistent SQLite database.
- Prevent duplicate titles using TMDB ID and media type.
- View and manage saved titles.
- Store watch status, favorite state, and personal rating.
- Store genres using a normalized many-to-many relationship.
- Filter the local library by genre.
- Track the current season and episode for TV series.
- Search the local library by partial title.
- Filter saved titles by watch status.
- View favorite titles.
- Filter the library by movies or TV series.
- Display filtered and searched titles using shared reusable display logic.

**Movie statuses**

- Plan to Watch
- Completed
- Dropped

**Series statuses**

- Plan to Watch
- Watching
- Completed
- Dropped

Personal ratings use a **1–10** scale and are available only for `Completed` or `Dropped` titles.

Changing a title back to `Plan to Watch`, or a series to `Watching`, clears its existing personal rating.

## Library Search and Views

v0.7.0 expands the local SQLite library with additional search and filtering options.

### Search My Library

Library titles can be searched using partial title matches.

For example:

```text {preview="false"}
Search: breaking

1. Breaking Bad (2008) [Series] Watching
```

Library searching uses SQL `LIKE` with `%` wildcards and parameterized queries.

Search results are ordered alphabetically by title.

### Filter by Status

Titles can be filtered by:

```text {preview="false"}
Currently Watching
Plan To Watch
Completed
Dropped
```

The selected menu option is mapped to the corresponding database status and queried using SQL `WHERE`.

### Favorites

The favorites view displays titles where:

```text {preview="false"}
favorite = 1
```

Favorite results are ordered alphabetically.

### Movies and Series

The library can be filtered by media type:

```text {preview="false"}
Movies
Series
```

A single database function handles both views using the stored TMDB media types:

```text {preview="false"}
movie
tv
```

### Reusable Display Logic

Search results, status filters, favorites, and media-type filters share a reusable title-display function.

This avoids repeating the same formatting logic across multiple library features.

## Series Progress

TV series can store a single current progress position:

```text {preview="false"}
--- Breaking Bad ---

Status: Watching
Progress: S04E12
Favorite: No
Personal Rating: Not rated
Genres: Drama, Crime
```

Progress is stored as:

```text {preview="false"}
current_season
current_episode
```

Season and episode values must both be positive integers.

Updating progress automatically:

- Saves the new season and episode.
- Changes the series status to `Watching`.
- Clears an existing personal rating.
- Preserves favorites and genres.

Movies do not display or store series progress.

## Database

WatchVault currently uses four SQLite tables:

```text {preview="false"}
titles
genres
title_genres
series_progress
```

### Genre Relationship

Genres use a many-to-many relationship:

```text {preview="false"}
titles
   ↕
title_genres
   ↕
genres
```

`title_genres` uses foreign keys and a composite primary key to connect titles and genres without duplicate relationships.

### Series Progress Relationship

`series_progress` stores one progress record per series:

```text {preview="false"}
titles
   │
   │ 0..1
   ↓
series_progress
```

`series_progress.title_id` is both:

- A primary key, preventing multiple progress rows for the same title.
- A foreign key referencing `titles(id)`.

SQLite `CHECK` constraints ensure that season and episode numbers are at least `1`.

Progress uses an UPSERT:

```text {preview="false"}
No progress exists
        ↓
      INSERT

Progress already exists
        ↓
UPDATE the existing row
```

Foreign-key enforcement is enabled for every SQLite connection.

## Technologies

- Python
- SQLite and Python's built-in `sqlite3`
- TMDB API
- `requests`
- `python-dotenv`

SQL currently includes:

- `SELECT`
- `INSERT`
- `INSERT OR IGNORE`
- `UPDATE`
- UPSERT with `ON CONFLICT`
- `WHERE`
- `LIKE`
- `JOIN`
- `ORDER BY`
- `CHECK`
- Foreign keys
- Composite primary keys
- `UNIQUE` constraints
- Parameterized queries

## Project Structure

```text {preview="false"}
.
├── api.py              # TMDB API communication
├── database.py         # SQLite queries and database operations
├── main.py             # CLI and application flow
├── schema.sql          # Relational database schema
├── validation.py       # Reusable input validation
├── tests/              # Reserved for future automated tests
├── .env                # Local TMDB token; not committed
├── watchvault.db       # Generated local database; not committed
└── .gitignore
```

## Setup

Install the dependencies:

```text {preview="false"}
python -m pip install requests python-dotenv
```

Create a `.env` file in the project root:

```text {preview="false"}
TMDB_TOKEN=your_token
```

Replace `your_token` with your TMDB API Read Access Token.

**Never commit your real TMDB token.**

## Run

From the project root:

```text {preview="false"}
python main.py
```

The main menu provides:

```text {preview="false"}
--- WatchVault ---

1. Search for a movie or series
2. My Library
3. Exit
```

Inside **My Library**:

```text {preview="false"}
1. View All Titles
2. Search My Library
3. Filter By Status
4. Filter By Genre
5. My Favorites
6. Filter by Media Type
7. Back
```

The Media Type submenu provides:

```text {preview="false"}
1. Movies
2. Series
3. Back
```

Movies can manage status, favorite state, and personal rating.

Series additionally provide:

```text {preview="false"}
Update Progress
Back
```

Library data and series progress are persisted locally and remain available after restarting WatchVault.

## Short Roadmap

Future goals include:

- External TMDB metadata refreshing and improved series progress handling
- JSON backup and import
- Automated testing, cleanup, documentation, and a v1.0 release