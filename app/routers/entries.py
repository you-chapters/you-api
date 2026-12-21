from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_current_user_id, get_entry_service
from app.models.entry import CreateEntryRequest, Entry
from app.services.entry_service import EntryService

router = APIRouter(prefix="/entries", tags=["entries"])


@router.post("", response_model=Entry, status_code=201)
def create_entry(request: CreateEntryRequest, user_id: str = Depends(get_current_user_id), service: EntryService = Depends(get_entry_service)) -> Entry:
    return service.create_entry(user_id, request)


@router.get("/on-this-day", response_model=list[Entry])
def get_on_this_day(
    user_id: str = Depends(get_current_user_id),
    service: EntryService = Depends(get_entry_service),
) -> list[Entry]:
    return service.get_on_this_day(user_id)


@router.get("/{entry_id}", response_model=Entry)
def get_entry(entry_id: str, user_id: str = Depends(get_current_user_id), service: EntryService = Depends(get_entry_service)) -> Entry:
    entry = service.get_entry(user_id, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry


@router.get("", response_model=list[Entry])
def list_entries(
    from_date: date | None = None,
    to_date: date | None = None,
    user_id: str = Depends(get_current_user_id),
    service: EntryService = Depends(get_entry_service),
) -> list[Entry]:
    return service.list_entries(user_id, from_date=from_date, to_date=to_date)
