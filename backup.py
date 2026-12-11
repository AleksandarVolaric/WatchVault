import json

from pathlib import Path

from datetime import datetime, timezone

from database import (
    get_all_titles,
    get_title_genres_for_export,
    get_series_progress,
    restore_library,
)

from validation import get_menu_choice


def export_library():
    titles = get_all_titles()
    exported_titles = []
    for row in titles:
        (
            title_id, 
            tmdb_id, 
            name, 
            media_type, 
            release_year, 
            status, 
            favorite, 
            personal_rating,
        ) = row

        genre_rows = get_title_genres_for_export(title_id)
        exported_genres = []
        for genre_row in genre_rows:
            (
                genre_tmdb_id,
                genre_name,
            ) = genre_row
            genre_data = {"tmdb_id": genre_tmdb_id , "name": genre_name}
            exported_genres.append(genre_data)

        series_progress = get_series_progress(title_id)
        progress_data = None
        if series_progress is not None:
            (
                current_season,
                current_episode,
            ) = series_progress
            progress_data = {"season": current_season, "episode": current_episode}

        title_data = {
            "tmdb_id": tmdb_id, "title": name,
            "media_type": media_type, "release_year": release_year,
            "status": status, "favorite": favorite, "personal_rating": personal_rating,
            "genres": exported_genres, "progress": progress_data
        }
        exported_titles.append(title_data)

    now = datetime.now(timezone.utc)

    exported_at = now.isoformat()
    filename = f"watchvault_backup_{now.strftime('%Y%m%d_%H%M%S_%f')}.json"

    backup_data = {
        "backup_version": 1, "titles": exported_titles,
        "exported_at": exported_at
    }
    file_created = False
    try:
        with open(filename, "x", encoding="utf-8") as file:
            file_created = True
            json.dump(backup_data, file, indent=4)
    except FileExistsError:
        print("Backup file already exists.")
    except OSError:
        if file_created:
            try:
                Path(filename).unlink()
            except OSError:
                pass
        print("Could not write backup file.")


def import_library():

    backup_files = sorted(Path(".").glob("watchvault_backup*.json"))

    if not backup_files:
        print("No backup files found.")
        return

    print("\n--- Available Backups ---")

    for number, backup_file in enumerate(backup_files, start=1):
        print(f"{number}. {backup_file.name}")

    choice = get_menu_choice("Choose a backup: ", 1, len(backup_files))
    selected_backup = backup_files[choice - 1]

    try:
        with open(selected_backup, "r", encoding="utf-8") as file:
            backup_data = json.load(file)
    except FileNotFoundError:
        print("Backup file not found.")
        return

    except json.JSONDecodeError:
        print("Invalid JSON backup")
        return

    except UnicodeDecodeError:
        print("Invalid UTF-8 backup file")
        return

    except OSError:
        print("Could not read backup file.")
        return

    if not isinstance(backup_data, dict):
        print("Invalid backup: root must be a dictionary.")
        return
        
    if type(backup_data.get("backup_version")) is not int or backup_data.get("backup_version") != 1:
        print("Unsupported backup version.")
        return

    exported_at = backup_data.get("exported_at")
    if not isinstance(exported_at, str) or not exported_at.strip():
        print("Invalid backup: exported_at must be a non-empty ISO 8601 string.")
        return

    try:
        exported_datetime = datetime.fromisoformat(exported_at)
    except (ValueError, OverflowError):
        print("Invalid backup: exported_at must be a valid ISO 8601 datetime.")
        return

    if exported_datetime.tzinfo is None or exported_datetime.utcoffset() is None:
        print("Invalid backup: exported_at must include timezone information.")
        return

    titles = backup_data.get("titles")
    if not isinstance(titles, list):
        print("Invalid backup: titles must be a list.")
        return

    seen_titles = set()
    
    for title_data in titles:
        if not isinstance(title_data, dict):
            print("Invalid backup: title must be a dictionary.")
            return

        required_fields = [
            "tmdb_id",
            "title",
            "media_type",
            "release_year",
            "status",
            "favorite",
            "personal_rating",
            "genres",
            "progress",
        ]
        for field in required_fields:
            if field not in title_data:
                print("Invalid backup: missing required field.")
                return

        tmdb_id = title_data.get("tmdb_id")
        if type(tmdb_id) is not int or tmdb_id <= 0:
            print("Invalid backup: TMDB ID must be a positive integer.")
            return

        title = title_data.get("title")
        if not isinstance(title, str) or not title.strip():
            print("Invalid backup: title must be a non-empty string.")
            return

        media_type = title_data.get("media_type")
        if media_type not in ["movie", "tv"]:
            print("Invalid backup: unsupported media type.")
            return

        release_year = title_data.get("release_year")
        if release_year is not None:
            if type(release_year) is not int or release_year <= 0:
                print("Invalid backup: release year must be a positive integer or null.")
                return

        status = title_data.get("status")
        if status not in ["plan_to_watch", "watching", "completed", "dropped"]:
            print("Invalid backup: unsupported status type")
            return

        favorite = title_data.get("favorite")
        if favorite not in [0, 1] or type(favorite) is not int:
            print("Invalid backup: favorite must be 0 or 1.")
            return

        personal_rating = title_data.get("personal_rating")
        if personal_rating is not None:
            if type(personal_rating) is not int or personal_rating < 1 or personal_rating > 10:
                print("Invalid backup: personal rating must be an integer between 1 and 10 or null.")
                return

        genres = title_data.get("genres") 
        if not isinstance(genres, list):
            print("Invalid backup: genres must be a list.")
            return
        for genre_data in genres:
            if not isinstance(genre_data, dict):
                print("Invalid backup: genre must be a dictionary.")
                return
            genre_tmdb_id = genre_data.get("tmdb_id")
            if type(genre_tmdb_id) is not int or genre_tmdb_id <= 0:
                print("Invalid backup: genre must be an integer higher than 0.")
                return
            genre_name = genre_data.get("name")
            if not isinstance(genre_name, str) or not genre_name.strip():
                print("Invalid backup: genre name must be a non-empty string.")
                return

        progress = title_data.get("progress")
        if progress is not None:
            if not isinstance(progress, dict):
                print("Invalid backup: progress must be a dictionary or null.")
                return
            season = progress.get("season")
            episode = progress.get("episode")
            if type(season) is not int or season <= 0:
                print("Invalid backup: season must be a positive integer.")
                return
            if type(episode) is not int or episode <= 0:
                print("Invalid backup: episode must be a positive integer.")
                return

        if media_type == "movie" and progress is not None:
            print("Invalid backup: movies cannot have series progress.")
            return
        
        if media_type == "movie" and status == "watching":
            print("Invalid backup: movies cannot have watching status.")
            return

        if status in ["plan_to_watch", "watching"] and personal_rating is not None:
            print("Invalid backup: ratings are only allowed for Completed or Dropped titles.")
            return

        title_identity = (tmdb_id, media_type)
        if title_identity in seen_titles:
            print("Invalid backup: duplicate title found.")
            return
        seen_titles.add(title_identity)

    print("Importing will update existing titles using backup data and add missing titles. Continue?")
    print("1. Yes")
    print("2. No")

    choice = get_menu_choice("Choose an option: ", 1, 2)

    if choice == 2:
        print("Import cancelled.")
        return
    
    restore_library(titles)
    print("Library imported successfully.")