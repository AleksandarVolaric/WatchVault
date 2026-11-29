# WatchVault

WatchVault is a Python command-line learning project for searching movies and TV series with the TMDB API and managing a personal library in a local SQLite database.

**Current version: v0.6.0**

The main learning focus of v0.6.0 is **series progress tracking, one-to-one relational data, SQL UPSERTs, and additional business-rule handling**.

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

## Series Progress

TV series can store a single current progress position:

```text
--- Breaking Bad ---

Status: Watching
Progress: S04E12
Favorite: No
Personal Rating: Not rated
Genres: Drama, Crime
```

Progress is stored as:

```text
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

```text
titles
genres
title_genres
series_progress
```

### Genre Relationship

Genres use a many-to-many relationship:

```text
titles
   ↕
title_genres
   ↕
genres
```

`title_genres` uses foreign keys and a composite primary key to connect titles and genres without duplicate relationships.

### Series Progress Relationship

`series_progress` stores one progress record per series:

```text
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

```text
No progress exists
→ INSERT

Progress already exists
→ UPDATE the existing row
```

Foreign-key enforcement is enabled for every SQLite connection.

## Technologies

- Python
- SQLite and Python's built-in `sqlite3`
- TMDB API
- `requests`
- `python-dotenv`
- SQL including:
  - `SELECT`
  - `INSERT`
  - `INSERT OR IGNORE`
  - `UPDATE`
  - UPSERT with `ON CONFLICT`
  - `WHERE`
  - `JOIN`
  - `ORDER BY`
  - `CHECK`
  - Foreign keys
  - Composite primary keys
  - `UNIQUE` constraints

## Project Structure

```text
.
├── api.py          # TMDB API communication
├── database.py     # SQLite queries and database operations
├── main.py         # CLI and application flow
├── schema.sql      # Relational database schema
├── validation.py   # Reusable input validation
├── tests/          # Reserved for future automated tests
├── .env            # Local TMDB token; not committed
├── watchvault.db   # Generated local database; not committed
└── .gitignore
```

## Setup

Install the dependencies:

`python -m pip install requests python-dotenv`

Create a `.env` file in the project root:

`TMDB_TOKEN=your_token`

Replace `your_token` with your TMDB API Read Access Token.

**Never commit your real TMDB token.**

## Run

From the project root:

`python main.py`

The main menu provides:

```text
--- WatchVault ---

1. Search for a movie or series
2. My Library
3. Exit
```

Inside **My Library**:

```text
1. View All Titles
2. Filter By Genre
3. Back
```

Movies can manage status, favorite state, and personal rating.

Series additionally provide:

```text
4. Update Progress
5. Back
```

Progress is persisted locally and remains available after restarting WatchVault.

## Short Roadmap

Future goals include:

- Library search, filtering, and additional views
- External TMDB metadata refreshing
- JSON backup and import
- Automated testing, cleanup, documentation, and a v1.0 release