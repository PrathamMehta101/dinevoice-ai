from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.reservation import (
    AvailabilityOut,
    DiningTableOut,
    ReservationCancelRequest,
    ReservationCreateRequest,
    ReservationOut,
    TableFloorPlanItem,
    TableFloorPlanOut,
)
from app.services.reservation_service import (
    cancel_reservation,
    create_reservation,
    find_available_tables,
    get_table_floor_plan,
)

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.get("/tables", response_model=TableFloorPlanOut)
def list_table_floor_plan(
    reservation_date: date = Query(...),
    reservation_time: time = Query(...),
    party_size: int = Query(..., ge=1, le=20),
    db: Session = Depends(get_db),
) -> TableFloorPlanOut:
    plan = get_table_floor_plan(
        db,
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
    )
    return TableFloorPlanOut(
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
        is_restaurant_open=plan["is_restaurant_open"],
        message=plan["message"],
        tables=[TableFloorPlanItem(**t) for t in plan["tables"]],
    )


@router.get("/availability", response_model=AvailabilityOut)
def check_availability(
    reservation_date: date = Query(...),
    reservation_time: time = Query(...),
    party_size: int = Query(..., ge=1, le=20),
    db: Session = Depends(get_db),
) -> AvailabilityOut:
    tables = find_available_tables(
        db,
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
    )
    return AvailabilityOut(
        reservation_date=reservation_date,
        reservation_time=reservation_time,
        party_size=party_size,
        available=len(tables) > 0,
        available_tables=[DiningTableOut.model_validate(t) for t in tables],
    )


@router.post("", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
def book_reservation(
    payload: ReservationCreateRequest, db: Session = Depends(get_db)
) -> ReservationOut:
    try:
        reservation = create_reservation(
            db,
            customer_name=payload.customer_name,
            customer_phone=payload.customer_phone,
            reservation_date=payload.reservation_date,
            reservation_time=payload.reservation_time,
            party_size=payload.party_size,
            special_requests=payload.special_requests,
            table_id=payload.table_id,
        )
        return ReservationOut.model_validate(reservation)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{reservation_id}/cancel", response_model=ReservationOut)
def cancel_existing_reservation(
    reservation_id: str,
    payload: ReservationCancelRequest | None = None,
    db: Session = Depends(get_db),
) -> ReservationOut:
    try:
        phone = payload.customer_phone if payload else None
        reservation = cancel_reservation(db, reservation_id=reservation_id, customer_phone=phone)
        return ReservationOut.model_validate(reservation)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
