import logging
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.authorization import require_verified_college
from app.core.errors import APIError
from app.core.passwords import hash_password
from app.models import Transfer, User
from app.schemas.drivers import DriverCreate, DriverItem, DriverUpdate
from app.services.auth import normalize_email

logger = logging.getLogger(__name__)


def _active_assignments_count(db: Session, driver_id: int) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Transfer)
            .where(
                Transfer.assigned_driver_user_id == driver_id,
                Transfer.status.in_(["preparing", "dispatched"]),
            )
        )
        or 0
    )


def _driver_to_item(db: Session, driver: User) -> DriverItem:
    count = _active_assignments_count(db, driver.id)
    return DriverItem(
        id=driver.id,
        college_id=driver.college_id,
        name=driver.name,
        email=driver.email,
        phone=driver.phone,
        role=driver.role,
        is_active=driver.is_active,
        active_assignments_count=count,
        created_at=driver.created_at,
        updated_at=driver.updated_at,
    )


def create_driver(db: Session, *, actor: User, payload: DriverCreate) -> DriverItem:
    if actor.role != "college_representative" or actor.college_id is None:
        raise APIError(403, "forbidden", "Only college representatives can create driver accounts.")

    require_verified_college(db, actor.college_id)

    normalized_email = normalize_email(str(payload.email))
    driver = User(
        college_id=actor.college_id,
        name=payload.name,
        email=normalized_email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role="driver",
        is_active=True,
    )
    db.add(driver)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise APIError(409, "email_conflict", "An account with this email already exists.") from exc

    db.refresh(driver)
    return _driver_to_item(db, driver)


def list_college_drivers(
    db: Session, *, actor: User, page: int = 1, page_size: int = 20
) -> tuple[list[DriverItem], int]:
    if actor.role != "college_representative" or actor.college_id is None:
        raise APIError(403, "forbidden", "Only college representatives can view college drivers.")

    if page < 1 or page_size < 1 or page_size > 100:
        raise APIError(422, "invalid_pagination", "Invalid pagination parameters.")

    base_query = select(User).where(User.college_id == actor.college_id, User.role == "driver")
    total = db.scalar(select(func.count()).select_from(base_query.subquery())) or 0
    drivers = db.scalars(base_query.order_by(User.name.asc(), User.id.asc()).offset((page - 1) * page_size).limit(page_size)).all()

    items = [_driver_to_item(db, d) for d in drivers]
    return items, total


def get_college_driver(db: Session, *, actor: User, driver_id: int) -> DriverItem:
    if actor.role != "college_representative" or actor.college_id is None:
        raise APIError(403, "forbidden", "Only college representatives can view driver details.")

    driver = db.get(User, driver_id)
    if driver is None or driver.college_id != actor.college_id or driver.role != "driver":
        raise APIError(404, "not_found", "Driver not found in your college.")

    return _driver_to_item(db, driver)


def update_driver(db: Session, *, actor: User, driver_id: int, payload: DriverUpdate) -> DriverItem:
    if actor.role != "college_representative" or actor.college_id is None:
        raise APIError(403, "forbidden", "Only college representatives can update driver accounts.")

    driver = db.get(User, driver_id)
    if driver is None or driver.college_id != actor.college_id or driver.role != "driver":
        raise APIError(404, "not_found", "Driver not found in your college.")

    if payload.name is not None:
        driver.name = payload.name
    if payload.phone is not None:
        driver.phone = payload.phone

    db.commit()
    db.refresh(driver)
    return _driver_to_item(db, driver)


def update_driver_status(db: Session, *, actor: User, driver_id: int, is_active: bool) -> DriverItem:
    if actor.role != "college_representative" or actor.college_id is None:
        raise APIError(403, "forbidden", "Only college representatives can change driver status.")

    driver = db.get(User, driver_id)
    if driver is None or driver.college_id != actor.college_id or driver.role != "driver":
        raise APIError(404, "not_found", "Driver not found in your college.")

    driver.is_active = is_active
    db.commit()
    db.refresh(driver)
    return _driver_to_item(db, driver)
