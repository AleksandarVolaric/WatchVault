# WatchVault

WatchVault is a Python command-line learning project for searching movies and TV series with the TMDB API and managing a personal library in a local SQLite database.

**Current version: v1.0.0**

The v1.0.0 release focuses on **a stable CLI library, JSON backup and restoration, SQLite transaction safety, input validation, automated pytest coverage, and TMDB API error handling**.

## Features

### TMDB Search

- Search for movies and TV series through TMDB.
- Display numbered search results with title, year, and media type.
- Select a result and retrieve detailed information using its TMDB ID.
- Display genres, TMDB rating, overview, runtime for movies, and season count for series.
- Handle missing dates, empty results, timeouts, network errors, and HTTP/API errors.
- Detect whether a selected title already exists in the local library.
- Refresh external metadata for existing titles without overwriting personal tracking information.

### Local Library

- Save selected titles to a persistent SQLite database.
- Prevent duplicate titles using TMDB ID and media type.
- View and manage saved movies and TV series.
- Store watch status, favorite state, and personal rating.
- Store genres using a normalized many-to-many relationship.
- Track the current season and episode for TV series.
- Search the local library using partial title matches.
- Filter saved titles by watch status.
- Filter titles by genre.
- View favorite titles.
- Filter the library by movies or TV series.
- Refresh external metadata while preserving personal information.
- Export and import the library using portable JSON backup files.

**Movie statuses**

- Plan to Watch
- Completed
- Dropped

**Series statuses**

- Plan to Watch
- Watching
- Completed
- Dropped

Personal ratings use a **1–10 scale** and are available only for Completed or Dropped titles.

Changing a title back to Plan to Watch, or a series to Watching, clears its existing personal rating.

## Library Search and Views

The local SQLite library provides several search and filtering options.

### Search My Library

Saved titles can be searched using partial title matches.

For example, searching for `breaking` can return Breaking Bad.

Library searching uses SQL `LIKE` with `%` wildcards and parameterized queries.

Results are ordered alphabetically by title.

### Filter by Status

Titles can be filtered by:

- Currently Watching
- Plan to Watch
- Completed
- Dropped

The selected option is mapped to the corresponding database status and queried using SQL `WHERE`.

### Favorites

The favorites view displays titles marked as favorites.

Results are ordered alphabetically.

### Movies and Series

The library can be filtered by media type.

WatchVault uses the TMDB media types `movie` and `tv`.

### Reusable Display Logic

Library searches, status filters, favorites, and media-type filters share reusable title-display logic.

This reduces duplicated formatting code across the application.

## JSON Backup and Restore

Portable JSON backups reconstruct the local WatchVault library.

Backups contain the information needed to reconstruct saved movies, TV series, genres, personal tracking data, and series progress.

Importing backups does not require an internet connection or access to the TMDB API.

### Export Library

The export feature retrieves saved information from SQLite and converts it into a structured JSON document.

The export process follows:

**SQLite → Python dictionaries and lists → JSON**

Each backup contains:

- Backup format version
- UTC export timestamp
- Saved movies and TV series
- TMDB IDs and media types
- Titles and release years
- Watch statuses
- Favorite states
- Personal ratings
- Genres with TMDB IDs and names
- Series progress, when available

Backup filenames include a timestamp with microsecond precision.

Example filename:

`watchvault_backup_20261208_143521_487134.json`

Backups use exclusive file creation to prevent accidentally overwriting an existing file with the same name.

### Backup Structure

The JSON format uses a top-level dictionary containing:

- `backup_version`
- `exported_at`
- `titles`

Each title is represented as a dictionary containing its metadata and personal tracking information.

Genres are stored as a nested list of dictionaries.

Series progress is stored as a nested dictionary containing season and episode numbers.

When no progress exists, the value is `null`.

Internal SQLite IDs are excluded from backups because they are specific to individual database installations.

Instead, WatchVault uses TMDB IDs and media types to identify titles during restoration.

### Import Library

The import feature allows users to restore saved information from a JSON backup.

Available backup files are displayed in a numbered selection menu.

After selecting a backup, WatchVault:

1. Reads the JSON file.
2. Validates its structure and contents.
3. Checks for duplicate title identities.
4. Requests confirmation before modifying SQLite.
5. Restores the library using database transactions.

The import process follows:

**JSON → Python dictionaries and lists → SQLite**

### Import Behavior

WatchVault uses an update-or-insert restoration strategy.

- Titles missing from the database are inserted.
- Existing titles are updated using the backup information.
- Titles absent from the backup remain untouched.
- Genre relationships are rebuilt using the backup data.
- Series progress is restored when present.
- Existing progress is removed when the backup explicitly contains `null`.

Existing titles are identified using their TMDB ID and media type.

The importer does not require confirmation for every individual title.

Instead, users confirm the restoration once before database modifications begin.

### Backup Validation

Before restoration, WatchVault validates the backup's structure and data.

Validation includes:

- Supported backup format version
- Valid, timezone-aware ISO 8601 `exported_at` timestamp
- Valid JSON root structure
- Titles stored as a list
- Required title fields
- Positive integer TMDB IDs
- Non-empty title names
- Supported media types
- Valid release years or `null`
- Supported watch statuses
- Favorite values of `0` or `1`
- Personal ratings between 1 and 10 or `null`
- Valid genre lists and dictionaries
- Positive integer genre IDs
- Non-empty genre names
- Valid series progress or `null`
- Duplicate title detection

Cross-field validation also checks WatchVault's business rules:

- Movies cannot have series progress.
- Movies cannot use the Watching status.
- Personal ratings are only allowed for Completed or Dropped titles.

The importer handles missing or unreadable backup files, malformed JSON, invalid UTF-8, and timestamp validation errors. Exclusive export creation prevents overwriting existing backups. If JSON writing fails after a new backup file is created, that incomplete file is removed; an existing backup is never deleted.

### Transaction Safety

Library restoration uses one SQLite connection and transaction for the complete import.

Restoration includes:

1. Inserting or updating titles.
2. Restoring personal tracking information.
3. Rebuilding genre relationships.
4. Inserting or updating genres.
5. Restoring or removing series progress.

If an SQL operation raises an error during the transaction, SQLite rolls back the changes made within that transaction.

This prevents partially committed library restorations.

## Metadata Refresh

Existing titles can refresh their external TMDB metadata without losing personal tracking information.

WatchVault identifies existing titles using:

**TMDB ID + media type**

New titles offer Add to Library.

Existing titles offer Refresh Metadata.

Refreshing updates:

- Title
- Release year
- Genres

Personal information remains unchanged:

- Watch status
- Favorite state
- Personal rating
- Series progress

### Genre Refresh

Genre relationships are replaced using the latest TMDB information.

Genre records are inserted when missing or updated when their names change.

Shared genre records remain available to other titles.

### Metadata Refresh Transaction

Title metadata and genre relationships are refreshed within the same SQLite transaction.

This ensures that related metadata changes are committed together or rolled back if an SQL error occurs.

## Series Progress

TV series can store a single current progress position.

For example:

**Breaking Bad**

- Status: Watching
- Progress: S04E12
- Favorite: No
- Personal Rating: Not rated
- Genres: Drama, Crime

Progress is stored using:

- `current_season`
- `current_episode`

Both values must be positive integers.

Updating progress automatically:

- Saves the selected season and episode.
- Changes the series status to Watching.
- Clears an existing personal rating.
- Preserves favorites and genres.

Movies do not support series progress.

### Completing a Series

When a series already has saved progress, changing its status to Completed offers:

1. Keep saved progress
2. Update progress
3. Cancel

When no progress exists, WatchVault offers:

1. Enter final progress
2. Complete without progress
3. Cancel

Series progress can remain saved after completion.

This allows WatchVault to preserve the last known watched position even when a series receives additional seasons or episodes later.

## Database

WatchVault uses four SQLite tables:

- `titles`
- `genres`
- `title_genres`
- `series_progress`

### Genre Relationships

Genres use a many-to-many relationship.

The `title_genres` table connects titles and genres using foreign keys.

A composite primary key prevents duplicate title-to-genre relationships.

### Series Progress Relationships

The `series_progress` table stores at most one progress record per title.

Its `title_id` is both a primary key and a foreign key referencing `titles(id)`.

SQLite `CHECK` constraints require season and episode numbers to be at least 1.

Progress updates use SQL UPSERT operations.

### Database Transactions

Multi-step database operations use SQLite transactions, including title and genre insertion, series progress and status updates, metadata refresh, and library restoration.

Related operations are committed together when successful.

If an SQL error occurs, the transaction is rolled back.

Foreign-key enforcement is enabled for SQLite connections.

## Technologies

- Python
- SQLite
- Python's built-in `sqlite3`
- TMDB API
- `requests`
- `python-dotenv`
- `json`
- `datetime`
- `pathlib`

SQL concepts used throughout the project include:

- `SELECT`
- `INSERT`
- `UPDATE`
- `DELETE`
- `INSERT OR IGNORE`
- UPSERT using `ON CONFLICT`
- `WHERE`
- `LIKE`
- `JOIN`
- `ORDER BY`
- Foreign keys
- Composite primary keys
- `UNIQUE` constraints
- `CHECK` constraints
- Parameterized queries
- Multi-step transactions

## Project Structure

- **`main.py`**: CLI menus and application flow
- **`database.py`**: SQLite queries and database operations
- **`api.py`**: TMDB API communication
- **`validation.py`**: Reusable input validation
- **`backup.py`**: JSON backup and restoration
- **`schema.sql`**: Relational database schema
- **`tests/`**: Automated pytest coverage
- **`.env`**: Local TMDB token, not committed
- **`watchvault.db`**: Generated local database, not committed
- **`CHANGELOG.md`**: Version history
- **`.gitignore`**: Git exclusions

Timestamped JSON backup files are also excluded from Git.

## Setup

1. Install a current Python 3 version.
2. From the project root, install the runtime dependencies:

   `python -m pip install -r requirements.txt`

3. Copy `.env.example` to `.env` in the project root:

   - Windows PowerShell: `Copy-Item .env.example .env`
   - macOS or Linux: `cp .env.example .env`

4. Add your TMDB API Read Access Token to `.env`:

   `TMDB_TOKEN=replace_with_your_tmdb_read_access_token`

5. Replace the example value with your own TMDB token.

**Never commit your real API token.**

## Run

From the project root:

`python main.py`

The main menu provides:

1. Search for a movie or series
2. My Library
3. Backup / Restore
4. Exit

### My Library

1. View All Titles
2. Search My Library
3. Filter By Status
4. Filter By Genre
5. My Favorites
6. Filter by Media Type
7. Back

### Backup / Restore

1. Export Library
2. Import Library
3. Back

Export creates a timestamped JSON backup.

Import displays available backups, validates the selected file, and requests confirmation before restoration.

Library data is stored locally and remains available after restarting WatchVault.

## Testing

Install pytest:

python -m pip install pytest

Run the automated test suite from the project root:

`python -m pytest`

The tests use temporary SQLite databases and temporary backup files. They do not use the real `watchvault.db` or personal backup files.

The suite covers database operations, backup restoration, transaction rollback, business-rule validation, TMDB API error responses, input validation, and the main transaction paths.

Manual CLI regression testing should also be performed after application changes.