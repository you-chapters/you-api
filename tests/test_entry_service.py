import pytest

from app.models.entry import CreateEntryRequest, Entry
from app.repositories.in_memory_entry_repository import InMemoryEntryRepository
from app.services.entry_service import EntryService


@pytest.fixture
def service() -> EntryService:
    return EntryService(InMemoryEntryRepository())


def test_create_entry_returns_entry_with_correct_fields(service: EntryService) -> None:
    entry = service.create_entry("user-1", CreateEntryRequest(entry="hello"))

    assert entry.user_id == "user-1"
    assert entry.entry == "hello"
    assert entry.entry_id
    assert entry.timestamp


def test_get_entry_returns_created_entry(service: EntryService) -> None:
    created = service.create_entry("user-1", CreateEntryRequest(entry="hello"))

    fetched = service.get_entry("user-1", created.entry_id)

    assert fetched == created


def test_get_entry_returns_none_for_wrong_user(service: EntryService) -> None:
    created = service.create_entry("user-1", CreateEntryRequest(entry="hello"))

    assert service.get_entry("user-2", created.entry_id) is None


def test_get_entry_returns_none_for_missing_id(service: EntryService) -> None:
    assert service.get_entry("user-1", "nonexistent") is None


def test_list_entries_returns_only_user_entries(service: EntryService) -> None:
    service.create_entry("user-1", CreateEntryRequest(entry="a"))
    service.create_entry("user-1", CreateEntryRequest(entry="b"))
    service.create_entry("user-2", CreateEntryRequest(entry="c"))

    entries = service.list_entries("user-1")

    assert len(entries) == 2
    assert all(e.user_id == "user-1" for e in entries)


def test_list_entries_returns_empty_for_unknown_user(service: EntryService) -> None:
    assert service.list_entries("unknown") == []


def test_list_entries_returns_latest_first(service: EntryService) -> None:
    e1 = service.create_entry("user-1", CreateEntryRequest(entry="first"))
    e2 = service.create_entry("user-1", CreateEntryRequest(entry="second"))
    e3 = service.create_entry("user-1", CreateEntryRequest(entry="third"))

    entries = service.list_entries("user-1")

    assert entries[0].entry_id == e3.entry_id
    assert entries[1].entry_id == e2.entry_id
    assert entries[2].entry_id == e1.entry_id


def test_list_entries_filters_by_from_date(service: EntryService) -> None:
    from datetime import date
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e2", entry="b", timestamp="2026-06-08T10:00:00+00:00"))

    entries = service.list_entries("user-1", from_date=date(2026, 6, 2))

    assert len(entries) == 1
    assert entries[0].entry_id == "e2"


def test_list_entries_filters_by_to_date(service: EntryService) -> None:
    from datetime import date
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e2", entry="b", timestamp="2026-06-08T10:00:00+00:00"))

    entries = service.list_entries("user-1", to_date=date(2026, 6, 7))

    assert len(entries) == 1
    assert entries[0].entry_id == "e1"


def test_list_entries_filters_by_date_range(service: EntryService) -> None:
    from datetime import date
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e2", entry="b", timestamp="2026-06-05T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e3", entry="c", timestamp="2026-06-10T10:00:00+00:00"))

    entries = service.list_entries("user-1", from_date=date(2026, 6, 2), to_date=date(2026, 6, 8))

    assert len(entries) == 1
    assert entries[0].entry_id == "e2"


def test_get_on_this_day_returns_entries_for_today(service: EntryService) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2025-06-11T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e2", entry="b", timestamp="2025-07-04T10:00:00+00:00"))

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        results = service.get_on_this_day("user-1")

    assert len(results) == 1
    assert results[0].entry_id == "e1"


def test_get_on_this_day_returns_empty_when_no_matching_entries(service: EntryService) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        results = service.get_on_this_day("user-1")

    assert results == []


def test_get_on_this_day_isolates_by_user(service: EntryService) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2025-06-11T10:00:00+00:00"))
    service._repository.save(Entry(user_id="user-2", entry_id="e2", entry="b", timestamp="2025-06-11T10:00:00+00:00"))

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        results = service.get_on_this_day("user-1")

    assert len(results) == 1
    assert results[0].user_id == "user-1"


def test_get_on_this_day_returns_latest_first(service: EntryService) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)
    service._repository.save(Entry(user_id="user-1", entry_id="e1", entry="a", timestamp="2023-06-11T08:00:00+00:00"))
    service._repository.save(Entry(user_id="user-1", entry_id="e2", entry="b", timestamp="2025-06-11T10:00:00+00:00"))

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        results = service.get_on_this_day("user-1")

    assert results[0].entry_id == "e2"
    assert results[1].entry_id == "e1"
