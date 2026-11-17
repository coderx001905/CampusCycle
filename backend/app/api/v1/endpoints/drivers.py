from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.authorization import (
    require_college_representative,
    require_driver,
)
from app.db.session import get_db
from app.models import User
from app.schemas.drivers import (
    DriverCreate,
    DriverItem,
    DriverStatusUpdate,
    DriverUpdate,
)
from app.schemas.transfers import DriverConfirmation, TransferItem
from app.services.drivers import (
    create_driver,
    get_college_driver,
    list_college_drivers,
    update_driver,
    update_driver_status,
)
from app.services.transfers import (
    driver_confirm_delivery,
    driver_confirm_pickup,
    get_driver_transfer,
    list_driver_transfers,
)

router = APIRouter(tags=["drivers"])


def _transfer_item(transfer) -> dict:
    return TransferItem.model_validate(transfer).model_dump(mode="json")


# ---------------------------------------------------------
# College Representative Driver Management Endpoints
# ---------------------------------------------------------

@router.post("/colleges/me/drivers", status_code=201)
def create_driver_account(
    payload: DriverCreate,
    user: User = Depends(require_college_representative),
    db: Session = Depends(get_db),
) -> dict:
    driver = create_driver(db, actor=user, payload=payload)
    return {"success": True, "data": driver.model_dump(mode="json")}


@router.get("/colleges/me/drivers")
def get_college_drivers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_college_representative),
    db: Session = Depends(get_db),
) -> dict:
    items, total = list_college_drivers(db, actor=user, page=page, page_size=page_size)
    return {
        "success": True,
        "data": {
            "items": [item.model_dump(mode="json") for item in items],
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    }


@router.get("/colleges/me/drivers/{driver_id}")
def get_single_college_driver(
    driver_id: int,
    user: User = Depends(require_college_representative),
    db: Session = Depends(get_db),
) -> dict:
    driver = get_college_driver(db, actor=user, driver_id=driver_id)
    return {"success": True, "data": driver.model_dump(mode="json")}


@router.patch("/colleges/me/drivers/{driver_id}")
def update_college_driver(
    driver_id: int,
    payload: DriverUpdate,
    user: User = Depends(require_college_representative),
    db: Session = Depends(get_db),
) -> dict:
    driver = update_driver(db, actor=user, driver_id=driver_id, payload=payload)
    return {"success": True, "data": driver.model_dump(mode="json")}


@router.patch("/colleges/me/drivers/{driver_id}/status")
def set_driver_status(
    driver_id: int,
    payload: DriverStatusUpdate,
    user: User = Depends(require_college_representative),
    db: Session = Depends(get_db),
) -> dict:
    driver = update_driver_status(db, actor=user, driver_id=driver_id, is_active=payload.is_active)
    return {"success": True, "data": driver.model_dump(mode="json")}


# ---------------------------------------------------------
# Driver Dashboard & Operation Endpoints
# ---------------------------------------------------------

@router.get("/driver/transfers")
def get_driver_assigned_transfers(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_driver),
    db: Session = Depends(get_db),
) -> dict:
    items, total = list_driver_transfers(
        db, driver=user, status=status, page=page, page_size=page_size
    )
    return {
        "success": True,
        "data": {
            "items": [_transfer_item(item) for item in items],
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    }


@router.get("/driver/transfers/{transfer_id}")
def get_single_driver_assigned_transfer(
    transfer_id: int,
    user: User = Depends(require_driver),
    db: Session = Depends(get_db),
) -> dict:
    transfer = get_driver_transfer(db, driver=user, transfer_id=transfer_id)
    return {"success": True, "data": _transfer_item(transfer)}


@router.post("/driver/transfers/{transfer_id}/pickup")
def confirm_pickup_as_driver(
    transfer_id: int,
    payload: DriverConfirmation | None = None,
    user: User = Depends(require_driver),
    db: Session = Depends(get_db),
) -> dict:
    notes = payload.notes if payload else None
    transfer = driver_confirm_pickup(db, driver=user, transfer_id=transfer_id, notes=notes)
    return {"success": True, "data": _transfer_item(transfer)}


@router.post("/driver/transfers/{transfer_id}/deliver")
def confirm_delivery_as_driver(
    transfer_id: int,
    payload: DriverConfirmation | None = None,
    user: User = Depends(require_driver),
    db: Session = Depends(get_db),
) -> dict:
    notes = payload.notes if payload else None
    transfer = driver_confirm_delivery(db, driver=user, transfer_id=transfer_id, notes=notes)
    return {"success": True, "data": _transfer_item(transfer)}
