import database
import backup
import validation

import sqlite3
import pytest
import json
import api
import main
import requests



@pytest.fixture
def test_db(tmp_path, monkeypatch):
    test_db_path = tmp_path / "test_watchvault.db"

    def test_get_connection():
        connection = sqlite3.connect(test_db_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    monkeypatch.setattr(database, "get_connection", test_get_connection)

    database.init_db()

    return test_db_path


def test_empty_database(test_db):
    titles = database.get_all_titles()

    assert titles == []


def test_add_title(test_db):
    added = database.add_title(1396, "Breaking Bad", "tv", 2008)

    titles = database.get_all_titles()

    assert added is True
    assert len(titles) == 1
    assert titles[0][2] == "Breaking Bad"


def test_duplicate_title(test_db):
    first_add = database.add_title(1396, "Breaking Bad", "tv", 2008)
    second_add = database.add_title(1396, "Breaking Bad", "tv", 2008)

    titles = database.get_all_titles()

    assert first_add is True
    assert second_add is False
    assert len(titles) == 1


def test_update_status(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.update_status(title_id, "watching")

    titles = database.get_all_titles()

    assert len(titles) == 1
    assert titles [0][5] == "watching"


@pytest.mark.parametrize("status", ["plan_to_watch", "watching"])
def test_status_change_clears_rating(test_db, status):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    updated = database.update_status_and_rating(title_id, status)

    title = database.get_all_titles()[0]
    assert updated is True
    assert title[5] == status
    assert title[7] is None


@pytest.mark.parametrize("status", ["completed", "dropped"])
def test_status_change_preserves_rating(test_db, status):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "plan_to_watch")
    database.update_rating(title_id, 8)

    updated = database.update_status_and_rating(title_id, status)

    title = database.get_all_titles()[0]
    assert updated is True
    assert title[5] == status
    assert title[7] == 8


def test_status_and_rating_update_rolls_back_on_failure(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    with sqlite3.connect(test_db) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TRIGGER fail_status_rating_update
            BEFORE UPDATE OF status ON titles
            BEGIN
                SELECT RAISE(ABORT, 'forced status failure');
            END
        """)

    updated = database.update_status_and_rating(title_id, "watching")

    title = database.get_all_titles()[0]
    assert updated is False
    assert title[5] == "completed"
    assert title[7] == 9


def test_update_favorite(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.update_favorite(title_id, 1)

    titles = database.get_all_titles()

    assert len(titles) == 1
    assert titles[0][6] == 1


def test_update_rating(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    titles = database.get_all_titles()

    assert len(titles) == 1
    assert titles [0][5] == "completed"
    assert titles [0][7] == 9


def test_title_genre_relationship(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.add_genre(18, "Drama")

    genre_id = database.get_genre_id(18)

    database.add_title_genre(title_id, genre_id)

    genres = database.get_title_genres(title_id)

    assert genres == ["Drama"]


def test_update_series_progress_and_tracking_success(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    updated = database.update_series_progress_and_tracking(title_id, 4, 11)

    title = database.get_all_titles()[0]
    assert updated is True
    assert database.get_series_progress(title_id) == (4, 11)
    assert title[5] == "watching"
    assert title[7] is None


def test_update_series_progress_and_tracking_rolls_back(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)
    database.set_series_progress(title_id, 1, 3)

    with sqlite3.connect(test_db) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TRIGGER fail_status_update
            BEFORE UPDATE OF status ON titles
            BEGIN
                SELECT RAISE(ABORT, 'forced status failure');
            END
        """)

    updated = database.update_series_progress_and_tracking(title_id, 4, 11)

    title = database.get_all_titles()[0]
    assert updated is False
    assert database.get_series_progress(title_id) == (1, 3)
    assert title[5] == "completed"
    assert title[7] == 9


def test_update_series_progress_existing_record_has_one_row(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")

    assert database.update_series_progress_and_tracking(title_id, 1, 3) is True
    assert database.update_series_progress_and_tracking(title_id, 2, 5) is True

    assert database.get_series_progress(title_id) == (2, 5)

    with sqlite3.connect(test_db) as connection:
        row_count = connection.execute(
            "SELECT COUNT(*) FROM series_progress WHERE title_id = ?",
            (title_id,),
        ).fetchone()[0]

    assert row_count == 1


def test_series_progress(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.set_series_progress(title_id, 1, 3)

    progress = database.get_series_progress(title_id)

    assert progress == (1, 3)

    database.set_series_progress(title_id, 2, 5)

    updated_progress = database.get_series_progress(title_id)

    assert updated_progress == (2, 5)


def test_refresh_title_metadata(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    title_id = database.get_title_id(1396, "tv")

    database.update_status(title_id, "completed")
    database.update_favorite(title_id, 1)
    database.update_rating(title_id, 9)
    database.set_series_progress(title_id, 5, 16)

    database.add_genre(18, "Drama")
    genre_id = database.get_genre_id(18)
    database.add_title_genre(title_id, genre_id)

    new_genres = [
        {"id": 80, "name": "Crime"}
    ]

    database.refresh_title_metadata(
        title_id,
        "Breaking Bad Updated",
        2009,
        new_genres
    )

    titles = database.get_all_titles()
    genres = database.get_title_genres(title_id)
    progress = database.get_series_progress(title_id)

    assert titles[0][2] == "Breaking Bad Updated"
    assert titles[0][4] == 2009
    assert genres == ["Crime"]

    assert titles[0][5] == "completed"
    assert titles[0][6] == 1
    assert titles[0][7] == 9
    assert progress == (5, 16)


def test_export_library(test_db, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    database.add_title(1396, "Breaking Bad", "tv", 2008)

    backup.export_library()

    backup_files = list(tmp_path.glob("watchvault_backup_*.json"))

    assert len(backup_files) == 1

    with open(backup_files[0], "r", encoding="utf-8") as file:
        data = json.load(file)

    assert data["backup_version"] == 1
    assert len(data["titles"]) == 1
    assert data["titles"][0]["title"] == "Breaking Bad"
    assert data["titles"][0]["tmdb_id"] == 1396
    assert data["titles"][0]["media_type"] == "tv"


def test_restore_library(test_db):
    backup_titles = [
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad",
            "media_type": "tv",
            "release_year": 2008,
            "status": "completed",
            "favorite": 1,
            "personal_rating": 10,
            "genres": [
                {"tmdb_id": 18, "name": "Drama"}
            ],
            "progress": {
                "season": 5,
                "episode": 16
            }
        }
    ]

    database.restore_library(backup_titles)

    titles = database.get_all_titles()

    title_id = database.get_title_id(1396, "tv")
    genres = database.get_title_genres(title_id)
    progress = database.get_series_progress(title_id)

    assert len(titles) == 1
    assert titles[0][2] == "Breaking Bad"
    assert titles[0][5] == "completed"
    assert titles[0][6] == 1
    assert titles[0][7] == 10

    assert genres == ["Drama"]
    assert progress == (5, 16)


def test_restore_transaction_rollback(test_db):
    backup_titles = [
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad",
            "media_type": "tv",
            "release_year": 2008,
            "status": "completed",
            "favorite": 1,
            "personal_rating": 10,
            "genres": [],
            "progress": None
        },
        {
            "tmdb_id": 60059,
            "title": None,
            "media_type": "tv",
            "release_year": 2015,
            "status": "completed",
            "favorite": 0,
            "personal_rating": 9,
            "genres": [],
            "progress": None
        }
    ]

    with pytest.raises(sqlite3.IntegrityError):
        database.restore_library(backup_titles)

    titles = database.get_all_titles()

    assert titles == []


def test_import_valid_genre(test_db, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    backup_data = {
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [
            {
                "tmdb_id": 1396,
                "title": "Breaking Bad",
                "media_type": "tv",
                "release_year": 2008,
                "status": "completed",
                "favorite": 1,
                "personal_rating": 10,
                "genres": [
                    {"tmdb_id": 18, "name": "Drama"}
                ],
                "progress": None
            }
        ]
    }

    backup_file = tmp_path / "watchvault_backup_test.json"

    with open(backup_file, "w", encoding="utf-8") as file:
        json.dump(backup_data, file)

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)

    backup.import_library()

    titles = database.get_all_titles()
    title_id = database.get_title_id(1396, "tv")
    genres = database.get_title_genres(title_id)

    assert len(titles) == 1
    assert genres == ["Drama"]


def test_import_invalid_genre(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    backup_data = {
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [
            {
                "tmdb_id": 1396,
                "title": "Breaking Bad",
                "media_type": "tv",
                "release_year": 2008,
                "status": "completed",
                "favorite": 1,
                "personal_rating": 10,
                "genres": [
                    {"tmdb_id": -18, "name": "Drama"}
                ],
                "progress": None
            }
        ]
    }

    backup_file = tmp_path / "watchvault_backup_test.json"

    with open(backup_file, "w", encoding="utf-8") as file:
        json.dump(backup_data, file)

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)

    backup.import_library()

    titles = database.get_all_titles()
    captured = capsys.readouterr()

    assert titles == []
    assert "Invalid backup: genre must be an integer higher than 0." in captured.out


def test_menu_choice_validation(monkeypatch):
    inputs = iter(["abc", "9", "3"])

    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))

    result = validation.get_menu_choice("Choose: ", 1, 5)

    assert result == 3


def test_add_title_with_genres_success(test_db):
    added = database.add_title_with_genres(
        1396,
        "Breaking Bad",
        "tv",
        2008,
        [{"id": 18, "name": "Drama"}],
    )

    title_id = database.get_title_id(1396, "tv")

    assert added is True
    assert title_id is not None
    assert database.get_title_genres(title_id) == ["Drama"]


def test_add_title_with_genres_rolls_back_when_genre_fails(test_db):
    added = database.add_title_with_genres(
        1396,
        "Breaking Bad",
        "tv",
        2008,
        [{"id": 18, "name": None}],
    )

    assert added is False
    assert database.get_all_titles() == []
    assert database.get_all_genres() == []


def test_add_title_with_genres_preserves_duplicate_prevention(test_db):
    genres = [{"id": 18, "name": "Drama"}]

    first_add = database.add_title_with_genres(
        1396, "Breaking Bad", "tv", 2008, genres
    )
    second_add = database.add_title_with_genres(
        1396, "Breaking Bad", "tv", 2008, genres
    )

    assert first_add is True
    assert second_add is False
    assert len(database.get_all_titles()) == 1


def test_movie_progress_is_rejected_by_all_progress_helpers(test_db):
    database.add_title(550, "Fight Club", "movie", 1999)
    title_id = database.get_title_id(550, "movie")

    with pytest.raises(sqlite3.IntegrityError):
        database.set_series_progress(title_id, 1, 1)
    assert database.update_series_progress_and_tracking(title_id, 1, 1) is False
    assert database.complete_series(title_id, 1, 1) is False
    assert database.get_series_progress(title_id) is None


@pytest.mark.parametrize("title_id", [999, -1, 0])
def test_progress_helpers_reject_nonexistent_title_ids(test_db, title_id):
    with pytest.raises(sqlite3.IntegrityError):
        database.set_series_progress(title_id, 1, 1)
    assert database.update_series_progress_and_tracking(title_id, 1, 1) is False
    assert database.complete_series(title_id, 1, 1) is False


@pytest.mark.parametrize("season,episode", [(5, None), (None, 16), (0, 16), (5, 0), (True, 16)])
def test_complete_series_rejects_incomplete_or_invalid_progress(test_db, season, episode):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")

    assert database.complete_series(title_id, season, episode) is False
    assert database.get_all_titles()[0][5] == "plan_to_watch"
    assert database.get_series_progress(title_id) is None


def test_valid_tv_progress_and_completion_still_work(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")

    assert database.update_series_progress_and_tracking(title_id, 4, 11) is True
    assert database.get_series_progress(title_id) == (4, 11)
    assert database.complete_series(title_id, 5, 16) is True

    title = database.get_all_titles()[0]
    assert title[5] == "completed"
    assert database.get_series_progress(title_id) == (5, 16)


def test_failed_status_and_progress_operations_show_cli_errors(test_db, monkeypatch, capsys):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    # Status failure
    choices = iter([1, 1, 1])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: None)
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))
    monkeypatch.setattr(main, "update_status_and_rating", lambda title_id, status: False)
    main.view_all_titles()
    assert "Could not update the watch status." in capsys.readouterr().out

    # Progress failure
    choices = iter([1, 4])
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))
    monkeypatch.setattr(main, "get_positive_number", lambda prompt: 2 if "season" in prompt.lower() else 5)
    monkeypatch.setattr(main, "update_series_progress_and_tracking", lambda title_id, season, episode: False)
    main.view_all_titles()
    captured = capsys.readouterr()
    assert "Could not update series progress." in captured.out
    assert "Breaking Bad was added" not in captured.out


def test_failed_completion_shows_cli_error(test_db, monkeypatch, capsys):
    database.add_title(1396, "Breaking Bad", "tv", 2008)

    choices = iter([1, 1, 3, 1])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: None)
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))
    monkeypatch.setattr(main, "get_positive_number", lambda prompt: 5 if "season" in prompt.lower() else 16)
    monkeypatch.setattr(main, "complete_series", lambda title_id, season=None, episode=None: False)

    main.view_all_titles()

    captured = capsys.readouterr()
    assert "Could not complete the series." in captured.out
    assert "was added" not in captured.out


def test_failed_title_add_shows_error_not_success(test_db, monkeypatch, capsys):
    monkeypatch.setattr(main, "search_titles", lambda search_text: [{
        "id": 1396,
        "media_type": "tv",
        "name": "Breaking Bad",
        "first_air_date": "2008-01-20",
    }])
    monkeypatch.setattr(main, "get_title_details", lambda title_id, media_type: {
        "name": "Breaking Bad",
        "first_air_date": "2008-01-20",
        "genres": [{"id": 18, "name": "Drama"}],
        "number_of_seasons": 5,
        "overview": "Overview",
        "vote_average": 9.5,
    })
    monkeypatch.setattr(main, "get_title_id", lambda tmdb_id, media_type: None)
    monkeypatch.setattr(main, "add_title_with_genres", lambda *args: False)
    choices = iter([1, 1])
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))
    monkeypatch.setattr(main, "get_non_empty_text", lambda prompt: "Breaking Bad")

    main.search_title_flow()

    captured = capsys.readouterr()
    assert "Could not add the title to your library." in captured.out
    assert "was added to your library" not in captured.out


@pytest.mark.parametrize("exported_at", [None, "", "   ", "not-a-date", "2026-12-10T10:00:00"])
def test_import_rejects_missing_or_invalid_exported_at(test_db, tmp_path, monkeypatch, capsys, exported_at):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_timestamp.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": exported_at,
        "titles": [],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    captured = capsys.readouterr()
    assert "Invalid backup: exported_at" in captured.out


def test_import_accepts_valid_utc_exported_at(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_valid_timestamp.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [],
    }), encoding="utf-8")

    choices = iter([1, 2])
    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: next(choices))
    backup.import_library()

    assert "Import cancelled." in capsys.readouterr().out


def test_import_permission_error_returns_cleanly(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_permission.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    def denied_open(file, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(backup, "open", denied_open, raising=False)
    backup.import_library()

    assert "Could not read backup file." in capsys.readouterr().out
    assert database.get_all_titles() == []


def test_import_invalid_utf8_returns_cleanly(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_utf8.json"
    backup_file.write_bytes(b"\xff\xfe\xfd")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    assert "Invalid UTF-8 backup file" in capsys.readouterr().out
    assert database.get_all_titles() == []


def test_export_write_failure_removes_new_incomplete_file(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    real_open = open

    def failing_dump_open(file, mode, encoding=None):
        opened_file = real_open(file, mode, encoding=encoding)

        def simulated_dump(backup_data, indent=None):
            opened_file.write('{"partial":')
            opened_file.flush()
            raise OSError("simulated write failure")

        opened_file.dump = simulated_dump
        return opened_file

    def failing_dump(data, file, indent=None):
        file.dump(data, indent=indent)

    monkeypatch.setattr("builtins.open", failing_dump_open)
    monkeypatch.setattr(backup.json, "dump", failing_dump)

    backup.export_library()

    assert "Could not write backup file." in capsys.readouterr().out
    assert list(tmp_path.glob("watchvault_backup_*.json")) == []


def test_existing_backup_is_not_deleted_by_exclusive_creation_error(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    existing_file = tmp_path / "watchvault_backup_existing.json"
    existing_file.write_text('{"valid":"existing"}', encoding="utf-8")

    def existing_file_open(file, mode, encoding=None):
        raise FileExistsError("already exists")

    monkeypatch.setattr("builtins.open", existing_file_open)
    monkeypatch.setattr(backup.json, "dump", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("dump should not run")))

    backup.export_library()

    assert existing_file.read_text(encoding="utf-8") == '{"valid":"existing"}'
    assert "Backup file already exists." in capsys.readouterr().out


def test_export_write_error_returns_cleanly(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def denied_open(file, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr("builtins.open", denied_open)
    backup.export_library()

    assert "Could not write backup file." in capsys.readouterr().out


def test_api_timeout(monkeypatch, capsys):

    def fake_get(*args, **kwargs):
        raise requests.exceptions.Timeout

    monkeypatch.setattr(api.requests, "get", fake_get)

    results = api.search_titles("Breaking Bad")

    captured = capsys.readouterr()

    assert results == []
    assert "The request timed out" in captured.out


# DATABASE RESTORATION AND INTEGRITY

def test_restore_existing_title_updates_metadata_and_personal_data(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "dropped")
    database.update_favorite(title_id, 0)
    database.update_rating(title_id, 4)
    database.set_series_progress(title_id, 2, 3)

    database.add_genre(18, "Drama")
    genre_id = database.get_genre_id(18)
    database.add_title_genre(title_id, genre_id)

    database.restore_library([
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad Updated",
            "media_type": "tv",
            "release_year": 2010,
            "status": "completed",
            "favorite": 1,
            "personal_rating": 10,
            "genres": [{"tmdb_id": 80, "name": "Crime"}],
            "progress": {"season": 5, "episode": 16},
        }
    ])

    title = database.get_all_titles()[0]
    assert title[2] == "Breaking Bad Updated"
    assert title[4] == 2010
    assert title[5] == "completed"
    assert title[6] == 1
    assert title[7] == 10
    assert database.get_title_genres(title_id) == ["Crime"]
    assert database.get_series_progress(title_id) == (5, 16)


def test_repeated_restoration_does_not_duplicate_titles(test_db):
    backup_titles = [
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad",
            "media_type": "tv",
            "release_year": 2008,
            "status": "completed",
            "favorite": 1,
            "personal_rating": 10,
            "genres": [],
            "progress": None,
        }
    ]

    database.restore_library(backup_titles)
    database.restore_library(backup_titles)

    assert len(database.get_all_titles()) == 1
    assert database.get_title_id(1396, "tv") is not None


def test_restore_preserves_title_absent_from_backup(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    database.add_title(60059, "Better Call Saul", "tv", 2015)

    breaking_bad_id = database.get_title_id(1396, "tv")
    saul_id = database.get_title_id(60059, "tv")
    database.update_status(breaking_bad_id, "completed")
    database.update_favorite(saul_id, 1)
    database.update_rating(saul_id, 8)
    database.set_series_progress(saul_id, 6, 13)

    database.restore_library([
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad Updated",
            "media_type": "tv",
            "release_year": 2009,
            "status": "dropped",
            "favorite": 0,
            "personal_rating": None,
            "genres": [],
            "progress": None,
        }
    ])

    saul = next(title for title in database.get_all_titles() if title[1] == 60059)
    assert saul[2] == "Better Call Saul"
    assert saul[4] == 2015
    assert saul[5] == "plan_to_watch"
    assert saul[6] == 1
    assert saul[7] == 8
    assert database.get_series_progress(saul_id) == (6, 13)


def test_restore_null_progress_removes_existing_progress(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 5, 16)

    database.restore_library([
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad",
            "media_type": "tv",
            "release_year": 2008,
            "status": "completed",
            "favorite": 0,
            "personal_rating": 9,
            "genres": [],
            "progress": None,
        }
    ])

    assert database.get_series_progress(title_id) is None


def test_restore_updates_existing_series_progress(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 1, 3)

    database.restore_library([
        {
            "tmdb_id": 1396,
            "title": "Breaking Bad",
            "media_type": "tv",
            "release_year": 2008,
            "status": "watching",
            "favorite": 0,
            "personal_rating": None,
            "genres": [],
            "progress": {"season": 4, "episode": 11},
        }
    ])

    assert database.get_series_progress(title_id) == (4, 11)


def test_restore_transaction_rolls_back_existing_record_update(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "dropped")

    backup_titles = [
        {
            "tmdb_id": 1396,
            "title": "Changed Name",
            "media_type": "tv",
            "release_year": 2020,
            "status": "completed",
            "favorite": 1,
            "personal_rating": 10,
            "genres": [],
            "progress": {"season": 2, "episode": 4},
        },
        {
            "tmdb_id": 60059,
            "title": None,
            "media_type": "tv",
            "release_year": 2015,
            "status": "completed",
            "favorite": 0,
            "personal_rating": 9,
            "genres": [],
            "progress": None,
        },
    ]

    with pytest.raises(sqlite3.IntegrityError):
        database.restore_library(backup_titles)

    title = database.get_all_titles()[0]
    assert title[1] == 1396
    assert title[2] == "Breaking Bad"
    assert title[4] == 2008
    assert title[5] == "dropped"
    assert title[6] == 0
    assert title[7] is None
    assert database.get_series_progress(title_id) is None


def test_foreign_keys_reject_invalid_title_genre_relationship(test_db):
    with pytest.raises(sqlite3.IntegrityError):
        database.add_title_genre(999, 999)


def test_foreign_keys_reject_progress_for_unknown_title(test_db):
    with pytest.raises(sqlite3.IntegrityError):
        database.set_series_progress(999, 1, 1)


# COMPLETE BACKUP COVERAGE

def test_full_export_import_round_trip(test_db, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_favorite(title_id, 1)
    database.update_rating(title_id, 9)
    database.set_series_progress(title_id, 5, 16)
    database.add_genre(18, "Drama")
    genre_id = database.get_genre_id(18)
    database.add_title_genre(title_id, genre_id)

    backup.export_library()
    backup_file = next(tmp_path.glob("watchvault_backup_*.json"))

    with sqlite3.connect(test_db) as connection:
        connection.execute("DELETE FROM series_progress")
        connection.execute("DELETE FROM title_genres")
        connection.execute("DELETE FROM titles")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    restored = database.get_all_titles()
    assert len(restored) == 1
    assert restored[0][1] == 1396
    assert restored[0][2] == "Breaking Bad"
    assert restored[0][4] == 2008
    assert restored[0][5] == "completed"
    assert restored[0][6] == 1
    assert restored[0][7] == 9

    restored_id = database.get_title_id(1396, "tv")
    assert database.get_title_genres(restored_id) == ["Drama"]
    assert database.get_series_progress(restored_id) == (5, 16)


def test_import_cancellation_makes_no_database_changes(test_db, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_cancel.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [],
    }), encoding="utf-8")

    choices = iter([1, 2])
    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: next(choices))

    database.add_title(1396, "Breaking Bad", "tv", 2008)
    backup.import_library()

    assert len(database.get_all_titles()) == 1


@pytest.mark.parametrize("invalid_version", [True, 2, "1", None])
def test_import_rejects_invalid_backup_version(test_db, tmp_path, monkeypatch, capsys, invalid_version):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_version.json"
    backup_file.write_text(json.dumps({
        "backup_version": invalid_version,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    captured = capsys.readouterr()
    assert "Unsupported backup version." in captured.out


def test_import_with_no_backup_files_returns_cleanly(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup.import_library()
    assert "No backup files found." in capsys.readouterr().out


def test_import_malformed_json_returns_cleanly(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_malformed.json"
    backup_file.write_text("{not valid json", encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    assert "Invalid JSON backup" in capsys.readouterr().out
    assert database.get_all_titles() == []


def test_import_rejects_duplicate_title_identity(test_db, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_duplicate.json"
    title = {
        "tmdb_id": 1396,
        "title": "Breaking Bad",
        "media_type": "tv",
        "release_year": 2008,
        "status": "completed",
        "favorite": 0,
        "personal_rating": 9,
        "genres": [],
        "progress": None,
    }
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [title, dict(title, title="Duplicate Name")],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    assert "Invalid backup: duplicate title found." in capsys.readouterr().out
    assert database.get_all_titles() == []


@pytest.mark.parametrize("field,invalid_value,message", [
    ("genres", "Drama", "Invalid backup: genres must be a list."),
    ("personal_rating", 11, "Invalid backup: personal rating must be an integer between 1 and 10 or null."),
    ("status", "watchlist", "Invalid backup: unsupported status type"),
    ("progress", {"season": 0, "episode": 1}, "Invalid backup: season must be a positive integer."),
])
def test_import_rejects_invalid_title_values(test_db, tmp_path, monkeypatch, capsys, field, invalid_value, message):
    monkeypatch.chdir(tmp_path)
    title = {
        "tmdb_id": 1396,
        "title": "Breaking Bad",
        "media_type": "tv",
        "release_year": 2008,
        "status": "completed",
        "favorite": 0,
        "personal_rating": 9,
        "genres": [],
        "progress": None,
    }
    title[field] = invalid_value

    backup_file = tmp_path / "watchvault_backup_invalid.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [title],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    assert message in capsys.readouterr().out
    assert database.get_all_titles() == []


@pytest.mark.parametrize("media_type,status,progress,message", [
    ("movie", "watching", None, "Invalid backup: movies cannot have watching status."),
    ("movie", "completed", {"season": 1, "episode": 1}, "Invalid backup: movies cannot have series progress."),
])
def test_import_rejects_invalid_movie_cross_field_values(test_db, tmp_path, monkeypatch, capsys, media_type, status, progress, message):
    monkeypatch.chdir(tmp_path)
    backup_file = tmp_path / "watchvault_backup_movie.json"
    backup_file.write_text(json.dumps({
        "backup_version": 1,
        "exported_at": "2026-12-10T10:00:00+00:00",
        "titles": [{
            "tmdb_id": 550,
            "title": "Fight Club",
            "media_type": media_type,
            "release_year": 1999,
            "status": status,
            "favorite": 0,
            "personal_rating": 9,
            "genres": [],
            "progress": progress,
        }],
    }), encoding="utf-8")

    monkeypatch.setattr(backup, "get_menu_choice", lambda *args: 1)
    backup.import_library()

    assert message in capsys.readouterr().out
    assert database.get_all_titles() == []


# TMDB API ERROR HANDLING

@pytest.mark.parametrize("exception", [
    requests.exceptions.ConnectionError("offline"),
    requests.exceptions.RequestException("network failure"),
])
def test_api_search_network_failures(monkeypatch, capsys, exception):
    def fake_get(*args, **kwargs):
        raise exception

    monkeypatch.setattr(api.requests, "get", fake_get)

    assert api.search_titles("Breaking Bad") == []
    assert "A network or API error occurred." in capsys.readouterr().out


def test_api_search_http_error(monkeypatch, capsys):
    class FakeResponse:
        def raise_for_status(self):
            raise requests.exceptions.HTTPError("401 Unauthorized")

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.search_titles("Breaking Bad") == []
    assert "A network or API error occurred." in capsys.readouterr().out


def test_api_details_timeout(monkeypatch, capsys):
    def fake_get(*args, **kwargs):
        raise requests.exceptions.Timeout

    monkeypatch.setattr(api.requests, "get", fake_get)

    assert api.get_title_details(1396, "tv") is None
    assert "The request timed out." in capsys.readouterr().out


def test_api_search_malformed_json(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            raise json.JSONDecodeError("invalid", "{", 0)

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.search_titles("Breaking Bad") == []


def test_api_search_missing_results_field(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {}

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.search_titles("Breaking Bad") == []


def test_api_search_result_missing_media_type(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"results": [{"id": 1396, "name": "Breaking Bad"}]}

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.search_titles("Breaking Bad") == []


def test_api_details_malformed_json_returns_none(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            raise json.JSONDecodeError("invalid", "{", 0)

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.get_title_details(1396, "tv") is None


@pytest.mark.parametrize("selected_media_type,payload", [
    ("movie", {}),
    ("tv", {"name": "Breaking Bad"}),
])
def test_api_details_missing_required_fields_returns_none(monkeypatch, selected_media_type, payload):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return payload

    monkeypatch.setattr(api.requests, "get", lambda *args, **kwargs: FakeResponse())

    assert api.get_title_details(1396, selected_media_type) is None


# INPUT VALIDATION

@pytest.mark.parametrize("valid_rating", [1, 10])
def test_rating_boundaries_accept_valid_values(monkeypatch, valid_rating):
    monkeypatch.setattr("builtins.input", lambda prompt: str(valid_rating))
    assert validation.get_rating("Rating: ") == valid_rating


@pytest.mark.parametrize("invalid_rating", ["0", "11", "abc", ""])
def test_rating_rejects_invalid_values(monkeypatch, invalid_rating):
    inputs = iter([invalid_rating, "5"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    assert validation.get_rating("Rating: ") == 5


def test_positive_number_accepts_one(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "1")
    assert validation.get_positive_number("Season: ") == 1


@pytest.mark.parametrize("invalid_number", ["0", "-1", "abc", ""])
def test_positive_number_rejects_invalid_values(monkeypatch, invalid_number):
    inputs = iter([invalid_number, "2"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    assert validation.get_positive_number("Episode: ") == 2


def test_empty_text_reprompts(monkeypatch):
    inputs = iter(["   ", "Breaking Bad"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    assert validation.get_non_empty_text("Title: ") == "Breaking Bad"


@pytest.mark.parametrize("validator,prompt", [
    (validation.get_menu_choice, "Choice: "),
    (validation.get_rating, "Rating: "),
    (validation.get_positive_number, "Number: "),
])
def test_unicode_numeric_edge_case_does_not_crash(monkeypatch, validator, prompt):
    if validator is validation.get_menu_choice:
        inputs = iter(["²", "1"])
        monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
        assert validator("Choice: ", 1, 3) == 1
    else:
        inputs = iter(["²", "1"])
        monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
        assert validator(prompt) == 1


# FOCUSED CLI BUSINESS RULES

@pytest.mark.parametrize("status_choice,new_status", [
    (1, "plan_to_watch"),
    (2, "watching"),
])
def test_series_status_change_to_plan_or_watching_clears_rating(test_db, monkeypatch, status_choice, new_status):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    choices = iter([1, 1, status_choice])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: None)
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))

    main.view_all_titles()

    title = database.get_all_titles()[0]
    assert title[5] == new_status
    assert title[7] is None


def test_series_progress_update_sets_watching_and_clears_rating(test_db, monkeypatch):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.update_status(title_id, "completed")
    database.update_rating(title_id, 9)

    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: None)
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: 1 if args[0].startswith("Choose a title") else 4)
    monkeypatch.setattr(main, "get_positive_number", lambda prompt: 2 if "season" in prompt.lower() else 5)

    main.view_all_titles()

    title = database.get_all_titles()[0]
    assert title[5] == "watching"
    assert title[7] is None
    assert database.get_series_progress(title_id) == (2, 5)


def test_complete_series_keeps_existing_progress(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 5, 16)

    completed = database.complete_series(title_id)

    title = database.get_all_titles()[0]
    assert completed is True
    assert title[5] == "completed"
    assert database.get_series_progress(title_id) == (5, 16)


def test_complete_series_with_final_progress_updates_both(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 1, 3)

    completed = database.complete_series(title_id, 5, 16)

    title = database.get_all_titles()[0]
    assert completed is True
    assert title[5] == "completed"
    assert database.get_series_progress(title_id) == (5, 16)


def test_complete_series_cancel_performs_no_database_changes(test_db, monkeypatch):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 5, 16)

    choices = iter([1, 1, 3, 3])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: database.get_series_progress(selected_id))
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))

    main.view_all_titles()

    title = database.get_all_titles()[0]
    assert title[5] == "plan_to_watch"
    assert database.get_series_progress(title_id) == (5, 16)


def test_complete_series_rolls_back_progress_when_status_fails(test_db):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 1, 3)

    with sqlite3.connect(test_db) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TRIGGER fail_completion_status
            BEFORE UPDATE OF status ON titles
            BEGIN
                SELECT RAISE(ABORT, 'forced completion failure');
            END
        """)

    completed = database.complete_series(title_id, 5, 16)

    title = database.get_all_titles()[0]
    assert completed is False
    assert title[5] == "plan_to_watch"
    assert database.get_series_progress(title_id) == (1, 3)


def test_series_completion_keeps_existing_progress(test_db, monkeypatch):
    database.add_title(1396, "Breaking Bad", "tv", 2008)
    title_id = database.get_title_id(1396, "tv")
    database.set_series_progress(title_id, 5, 16)

    choices = iter([1, 1, 3, 1])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: database.get_series_progress(selected_id))
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))

    main.view_all_titles()

    assert database.get_all_titles()[0][5] == "completed"
    assert database.get_series_progress(title_id) == (5, 16)


def test_movie_status_choices_do_not_include_watching(test_db, monkeypatch):
    database.add_title(550, "Fight Club", "movie", 1999)

    choices = iter([1, 1, 1])
    monkeypatch.setattr(main, "get_all_titles", lambda: database.get_all_titles())
    monkeypatch.setattr(main, "get_title_genres", lambda selected_id: [])
    monkeypatch.setattr(main, "get_series_progress", lambda selected_id: None)
    monkeypatch.setattr(main, "get_menu_choice", lambda *args: next(choices))

    main.view_all_titles()

    assert database.get_all_titles()[0][5] == "plan_to_watch"
