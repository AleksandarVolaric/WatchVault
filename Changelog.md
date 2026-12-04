# Changelog

All notable changes to WatchVault will be documented in this file.

Detailed changelog entries begin with v0.8.0. Earlier versions are summarized by their primary development milestone.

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