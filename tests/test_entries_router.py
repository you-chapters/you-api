import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_current_user_id, get_entry_service
from app.main import app
from app.repositories.in_memory_entry_repository import InMemoryEntryRepository
from app.services.entry_service import EntryService

USER_ID = "test-user"


@pytest.fixture
def client() -> TestClient:
    service = EntryService(InMemoryEntryRepository())
    app.dependency_overrides[get_entry_service] = lambda: service
    app.dependency_overrides[get_current_user_id] = lambda: USER_ID
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def service_client():
    repo = InMemoryEntryRepository()
    service = EntryService(repo)
    app.dependency_overrides[get_entry_service] = lambda: service
    app.dependency_overrides[get_current_user_id] = lambda: USER_ID
    yield TestClient(app), service
    app.dependency_overrides.clear()


def test_create_entry(client: TestClient) -> None:
    response = client.post("/entries", json={"entry": "hello"})

    assert response.status_code == 201
    data = response.json()
    assert data["entry"] == "hello"
    assert data["user_id"] == USER_ID
    assert data["entry_id"]
    assert data["timestamp"]


def test_get_entry(client: TestClient) -> None:
    created = client.post("/entries", json={"entry": "hello"}).json()

    response = client.get(f"/entries/{created['entry_id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_entry_not_found(client: TestClient) -> None:
    response = client.get("/entries/nonexistent")

    assert response.status_code == 404


def test_list_entries(client: TestClient) -> None:
    client.post("/entries", json={"entry": "a"})
    client.post("/entries", json={"entry": "b"})

    response = client.get("/entries")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_entries_empty(client: TestClient) -> None:
    response = client.get("/entries")

    assert response.status_code == 200
    assert response.json() == []
def test_create_entry_with_location(client: TestClient) -> None:
    response = client.post("/entries", json={"entry": "hello", "location": "NYC"})

    assert response.status_code == 201
    assert response.json()["location"] == "NYC"


def test_create_entry_location_defaults_to_none(client: TestClient) -> None:
    response = client.post("/entries", json={"entry": "hello"})

    assert response.status_code == 201
    assert response.json()["location"] is None


def test_create_entry_rejects_oversized_entry(client: TestClient) -> None:
    response = client.post("/entries", json={"entry": "x" * 10_001})

    assert response.status_code == 422


def test_list_entries_with_from_date(service_client) -> None:
    from app.models.entry import Entry
    client, service = service_client
    service._repository.save(Entry(user_id=USER_ID, entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id=USER_ID, entry_id="e2", entry="b", timestamp="2026-06-08T10:00:00+00:00"))

    response = client.get("/entries?from_date=2026-06-02")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["entry_id"] == "e2"


def test_list_entries_with_to_date(service_client) -> None:
    from app.models.entry import Entry
    client, service = service_client
    service._repository.save(Entry(user_id=USER_ID, entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id=USER_ID, entry_id="e2", entry="b", timestamp="2026-06-08T10:00:00+00:00"))

    response = client.get("/entries?to_date=2026-06-07")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["entry_id"] == "e1"


def test_list_entries_with_date_range(service_client) -> None:
    from app.models.entry import Entry
    client, service = service_client
    service._repository.save(Entry(user_id=USER_ID, entry_id="e1", entry="a", timestamp="2026-06-01T10:00:00+00:00"))
    service._repository.save(Entry(user_id=USER_ID, entry_id="e2", entry="b", timestamp="2026-06-05T10:00:00+00:00"))
    service._repository.save(Entry(user_id=USER_ID, entry_id="e3", entry="c", timestamp="2026-06-10T10:00:00+00:00"))

    response = client.get("/entries?from_date=2026-06-02&to_date=2026-06-08")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["entry_id"] == "e2"


def test_get_on_this_day_returns_entries(service_client) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    from app.models.entry import Entry
    client, service = service_client
    service._repository.save(Entry(user_id=USER_ID, entry_id="e1", entry="a", timestamp="2025-06-11T10:00:00+00:00"))
    service._repository.save(Entry(user_id=USER_ID, entry_id="e2", entry="b", timestamp="2025-07-04T10:00:00+00:00"))
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        response = client.get("/entries/on-this-day")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["entry_id"] == "e1"


def test_get_on_this_day_returns_empty_list(service_client) -> None:
    from unittest.mock import patch
    from datetime import datetime, timezone
    client, _ = service_client
    fixed = datetime(2026, 6, 11, 12, 0, 0, tzinfo=timezone.utc)

    with patch("app.services.entry_service.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        response = client.get("/entries/on-this-day")

    assert response.status_code == 200
    assert response.json() == []
