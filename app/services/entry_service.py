import uuid
from datetime import date, datetime, timedelta, timezone

from app.models.entry import CreateEntryRequest, Entry
from app.repositories.entry_repository import EntryRepository


class EntryService:
    def __init__(self, repository: EntryRepository) -> None:
        self._repository = repository

    def create_entry(self, user_id: str, request: CreateEntryRequest) -> Entry:
        entry = Entry(
            user_id=user_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            entry_id=str(uuid.uuid4()),
            entry=request.entry,
            location=request.location,
        )
        self._repository.save(entry)
        return entry

    def get_entry(self, user_id: str, entry_id: str) -> Entry | None:
        return self._repository.get(user_id, entry_id)

    def list_entries(self, user_id: str, from_date: date | None = None, to_date: date | None = None) -> list[Entry]:
        from_ts = from_date.isoformat() if from_date is not None else None
        to_ts = (to_date + timedelta(days=1)).isoformat() if to_date is not None else None
        entries = self._repository.list_by_user(user_id, from_ts=from_ts, to_ts=to_ts)
        return sorted(entries, key=lambda e: e.timestamp, reverse=True)

    def get_on_this_day(self, user_id: str) -> list[Entry]:
        today = datetime.now(timezone.utc)
        return self._repository.list_by_day(user_id, today.month, today.day)

