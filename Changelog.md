# Changelog

All notable changes to WatchVault will be documented in this file.

Detailed changelog entries begin with v0.7.0. Earlier versions are summarized by their primary development milestone.


## v1.0.0 - Final Stabilization and Testing

### Added

- Automated pytest coverage for database operations, backup restoration, transaction rollback, validation, TMDB API error handling, input validation, and CLI transaction paths.
- Temporary SQLite databases and temporary backup files for isolated tests.
- Runtime dependency configuration through `requirements.txt` and safe environment setup through `.env.example`.

### Changed

- Made title-and-genre insertion, series progress tracking, status/rating updates, and series completion use atomic database operations where applicable.
- Added validation preventing series progress from being assigned to movies or nonexistent titles.
- Added argument validation to series completion without changing the option to preserve existing progress or complete without progress.
- Updated compound database operations to report failures to the CLI instead of silently continuing.

### Backup and Validation Improvements

- Validated backup format versions, including rejecting boolean `true` as version 1.
- Added timezone-aware ISO 8601 validation for the `exported_at` export timestamp.
- Improved handling of missing, unreadable, malformed, and invalid UTF-8 backup files.
- Added safe handling for backup export write failures.
- Removed newly created incomplete backup files after export write failures while preserving existing backups.
- Kept exclusive backup creation and existing backup filenames unchanged.

### API and Input Improvements

- Added safer TMDB JSON response and response-shape handling for search and detail requests.
- Added handling for malformed or unexpected TMDB responses.
- Added ASCII-only numeric input validation to prevent Unicode numeric characters from raising conversion errors.

### Documentation and Configuration

- Updated project documentation for v1.0.0 setup, testing, and final release preparation.
- Updated `.gitignore` for Python caches, virtual environments, databases, temporary files, and backup JSON files while keeping `.env.example` trackable.


## v0.9.0 - JSON Backup and Library Restoration

### Added

- JSON library export and import functionality.
- New `backup.py` module for backup management.
- Backup / Restore submenu in the main CLI.
- Timestamped JSON backup filenames with microsecond precision.
- Exclusive file creation to prevent overwriting existing backups.
- Numbered selection menu for available backup files.
- Backup format version and UTC export timestamp.
- Export of complete library information, including:
  - Movies and TV series
  - TMDB IDs and media types
  - Titles and release years
  - Watch statuses
  - Favorites and personal ratings
  - Genres and their TMDB IDs
  - Series progress
- Import confirmation before modifying the database.
- Offline library restoration without requiring TMDB API access.

### Changed

- Existing titles are updated using backup information during import.
- Missing titles are inserted automatically.
- Titles absent from the backup remain unchanged.
- Genre relationships are rebuilt using the imported data.
- Existing series progress is updated or removed to match the backup.
- Internal SQLite IDs are regenerated when necessary rather than copied from JSON backups.
- Backup files are excluded from Git tracking.

### Validation and Error Handling

- Added backup format and JSON structure validation.
- Added required-field and data-type validation.
- Added validation for title identities, statuses, ratings, favorites, genres and series progress.
- Added cross-field validation for WatchVault business rules.
- Added duplicate title detection using Python sets.
- Added handling for missing backup files and malformed JSON.
- Added import cancellation before database changes begin.

### Technical

- Added JSON serialization and deserialization using Python's built-in `json` module.
- Added timestamp generation using `datetime`.
- Added backup-file discovery using `pathlib`.
- Implemented transaction-based restoration across related SQLite tables.
- Added INSERT/UPDATE handling for existing and new titles.
- Added genre UPSERT operations and relationship reconstruction.
- Added series-progress UPSERT and DELETE operations.
- Preserved SQLite foreign-key relationships during restoration.

### Testing

- Tested JSON export and import with populated and empty libraries.
- Verified restoration of titles, genres, personal data and series progress.
- Verified repeated imports do not create duplicate titles.
- Verified existing-title updates restore backup values.
- Verified removal of saved progress when the backup contains `null`.
- Tested missing-file and malformed-JSON handling.
- Verified SQLite transaction rollback behavior.
- Tested timestamped backup creation and file selection.
- Verified import cancellation.
- Completed manual regression testing of existing library features and TMDB metadata refresh.


## v0.8.0 - Metadata Refresh and Data Preservation

### Added

- Existing-title detection using TMDB ID and media type.
- Metadata refresh option for titles already stored in the local library.
- External metadata refreshing for:
  - Title
  - Release year
  - Genres
- Genre relationship replacement using the latest TMDB genre data.
- Genre metadata updating using SQL UPSERT behavior.
- Multi-step metadata refreshing within a single SQLite transaction.
- Improved series completion flow with options to preserve or update saved progress.
- Final progress entry when completing a series without previously saved progress.
- Cancel options that prevent unwanted series completion changes.

### Changed

- Existing TMDB titles now offer **Refresh Metadata** instead of attempting another library insert.
- `get_title_id()` now safely returns `None` when a title is not found.
- Completing a series no longer requires losing or ignoring the last known progress position.
- Genre relationships are rebuilt during metadata refresh while shared genre records remain available to other titles.
- Genre names can be updated when TMDB metadata changes.
- External metadata updates now preserve personal WatchVault data:
  - Watch status
  - Favorite state
  - Personal rating
  - Series progress

### Technical

- Added SQL `DELETE` for replacing title-to-genre relationships.
- Added another use of `ON CONFLICT ... DO UPDATE` for refreshed genre metadata.
- Combined title, release-year, and genre refreshing into one database transaction.
- Reused existing internal SQLite IDs and foreign-key relationships when rebuilding refreshed metadata.

## v0.7.0 - Library Search and Views

### Added

- Local library searching using partial title matches.
- SQL `LIKE` queries with `%` wildcards for title searching.
- Alphabetical ordering of library search results.
- Filtering titles by watch status:
  - Currently Watching
  - Plan to Watch
  - Completed
  - Dropped
- Favorites view for displaying favorite titles.
- Media-type filtering for movies and TV series.
- Reusable `display_titles()` function for shared library result formatting.

### Changed

- Expanded the My Library menu with the new search and filtering options.
- Reduced duplicated display logic across library search, status filtering, favorites, and media-type filtering.
- Library filtering queries now consistently use SQL `WHERE` and `ORDER BY`.

## Previous Releases

### v0.6.0 - Series Progress

- Added current season and episode tracking for TV series.
- Added the `series_progress` table.
- Added SQL UPSERT behavior using `ON CONFLICT`.
- Updating progress changes a series to Watching and clears an existing personal rating.

### v0.5.0 - Genres

- Added TMDB genre storage.
- Added normalized `genres` and `title_genres` tables.
- Introduced a many-to-many database relationship.
- Added genre filtering to the local library.
- Added SQL `JOIN` usage.

### v0.4.0 - Personal Tracking

- Added watch statuses for movies and TV series.
- Added favorite tracking.
- Added personal ratings from 1–10.
- Added editing of personal library state.
- Restricted ratings to Completed and Dropped titles.

### v0.3.0 - Local SQLite Library

- Added persistent local SQLite storage.
- Added `database.py` and `schema.sql`.
- Added the `titles` table.
- Connected TMDB data to the local database.
- Added duplicate prevention using TMDB ID and media type.

### v0.2.0 - Title Details and Confirmation

- Added detailed TMDB requests using selected title IDs.
- Added title details including genres, overview, rating, runtime, and season information.
- Added confirmation before adding a title to the library.

### v0.1.0 - TMDB API Fundamentals

- Added TMDB authentication using a local `.env` file.
- Added movie and TV series searching.
- Added HTTP requests, query parameters, and JSON response handling.
- Added numbered search results and result selection.
- Added basic timeout, network, API, missing-date, and empty-result handling.