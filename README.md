# WatchVault

WatchVault is a Python command-line learning project for searching movies and TV series with the TMDB API and managing a personal library in a local SQLite database.

**Current version: v0.8.0**

The main learning focus of v0.8.0 is **refreshing external API metadata, preserving personal user data during updates, coordinating related SQL operations, and using transactions for multi-step database changes**.

## Features

### TMDB Search

- Search for movies and TV series through TMDB.
- Display numbered search results with title, year, and media type.
- Select a result and request detailed information using its TMDB ID.
- Display genres, TMDB rating, overview, runtime for movies, and season count for series.
- Handle missing dates, empty results, timeouts, network errors, and HTTP/API errors.
- Detect whether a selected TMDB title already exists in the local WatchVault library.
- Offer metadata refreshing for existing titles instead of attempting to add duplicates.

### Local Library

- Save selected titles to a persistent SQLite database.
- Prevent duplicate titles using TMDB ID and media type.
- View and manage saved titles.
- Store watch status, favorite state, and personal rating.
- Store genres using a normalized many-to-many relationship.
- Filter the local library by genre.
- Track the current season and episode for TV series.
- Search the local library using partial title matches.
- Filter saved titles by watch status.
- View favorite titles.
- Filter the library by movies or TV series.
- Display filtered and searched titles using shared reusable display logic.
- Refresh external TMDB metadata while preserving personal library data.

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

The local SQLite library provides several search and filtering views.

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

The favorites view displays titles marked as favorites.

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

Library searches, status filters, favorites, and media-type filters share reusable title-display logic.

This avoids repeating the same formatting code across multiple library features.

## Metadata Refresh

v0.8.0 adds metadata refreshing for titles that already exist in the local WatchVault library.

Titles are recognized using their:

```text {preview="false"}
TMDB ID + media type
```

When a selected TMDB title is not yet stored locally, WatchVault offers:

```text {preview="false"}
1. Add to Library
2. Back
```

When the selected title already exists, WatchVault instead offers:

```text {preview="false"}
1. Refresh Metadata
2. Back
```

Refreshing updates external metadata including:

- Title
- Release year
- Genres

Personal WatchVault data is preserved:

- Watch status
- Favorite state
- Personal rating
- Series progress

WatchVault does not automatically change personal state when external metadata changes.

For example, refreshing a completed series does not automatically change it back to `Watching`.

The user remains responsible for deciding how personal tracking state should change.

### Genre Refresh

Genres are refreshed together with title metadata.

Existing genre relationships for the selected title are removed and rebuilt using the latest TMDB genre data.

Genre records are inserted when missing or updated when their TMDB genre name changes.

Only the selected title's relationships are replaced. Genre records that may still be used by other titles are preserved.

### Metadata Refresh Transaction

Title metadata and genre relationships are refreshed using the same SQLite connection and transaction.

The refresh performs several related operations:

```text {preview="false"}
Update title and release year
        ↓
Remove old title-genre relationships
        ↓
Insert or update current genres
        ↓
Retrieve local genre IDs
        ↓
Rebuild title-genre relationships
```

These changes are treated as one database operation rather than several unrelated updates.

Personal tracking fields are not included in the refresh SQL and therefore remain unchanged.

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

### Completing a Series

v0.8.0 improves the relationship between series progress and the `Completed` status.

When a series already has saved progress and is changed to `Completed`, WatchVault allows the user to:

```text {preview="false"}
1. Keep saved progress
2. Update progress
3. Cancel
```

This allows the final watched position to be corrected before completion without automatically deleting existing progress.

When no progress exists, WatchVault allows the user to:

```text {preview="false"}
1. Enter final progress
2. Complete without progress
3. Cancel
```

Series progress is preserved after completion.

This means a completed series can retain the last known watched position if additional seasons or episodes are released later.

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

Metadata refreshing replaces only the relevant title's relationships rather than deleting shared genre records.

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
- `DELETE`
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
- Multi-step transactions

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
├── CHANGELOG.md        # Version history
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

Movies can manage status, favorite state, and personal rating.

Series additionally provide progress tracking.

Library data, personal tracking state, genre relationships, and series progress are persisted locally and remain available after restarting WatchVault.

## Short Roadmap

Future goals include:

- JSON backup and import
- Automated testing and isolated test databases
- Final code cleanup and documentation
- `requirements.txt` and `.env.example`
- Manual regression testing and a v1.0.0 release