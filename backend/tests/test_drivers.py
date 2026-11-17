from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.core.passwords import hash_password, verify_password
from app.core.security import create_access_token
from app.db.session import create_database_engine, get_db
from app.main import create_app
from app.models import Base, College, Request, Resource, Transfer, TransferStatusHistory, User


@pytest.fixture
def driver_ctx(tmp_path: Path):
    engine = create_database_engine(f"sqlite:///{(tmp_path / 'drivers.sqlite3').as_posix()}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        jwt_secret_key="driver-test-jwt-secret-key-with-sufficient-length",
        csrf_secret_key="driver-test-csrf-secret-key-with-sufficient-length",
        cors_origins=["http://localhost:5173"],
    )

    with sessions.begin() as db:
        colleges = {
            "source": College(
                name="Source University",
                address="100 Source Ave",
                city="North City",
                contact_email="source@example.edu",
                verification_status="verified",
            ),
            "dest": College(
                name="Destination University",
                address="200 Dest Blvd",
                city="South City",
                contact_email="dest@example.edu",
                verification_status="verified",
            ),
            "other": College(
                name="Other College",
                address="300 Other Rd",
                city="East City",
                contact_email="other@example.edu",
                verification_status="verified",
            ),
            "pending": College(
                name="Pending College",
                address="400 Pending Rd",
                city="West City",
                contact_email="pending@example.edu",
                verification_status="pending",
            ),
        }
        db.add_all(colleges.values())
        db.flush()

        users = {
            "source_rep": User(
                name="Source Rep",
                email="source-rep@example.edu",
                password_hash=hash_password("RepPassword123!"),
                role="college_representative",
                college_id=colleges["source"].id,
                is_active=True,
            ),
            "dest_rep": User(
                name="Dest Rep",
                email="dest-rep@example.edu",
                password_hash=hash_password("RepPassword123!"),
                role="college_representative",
                college_id=colleges["dest"].id,
                is_active=True,
            ),
            "other_rep": User(
                name="Other Rep",
                email="other-rep@example.edu",
                password_hash=hash_password("RepPassword123!"),
                role="college_representative",
                college_id=colleges["other"].id,
                is_active=True,
            ),
            "admin": User(
                name="Platform Admin",
                email="admin@example.edu",
                password_hash=hash_password("AdminPassword123!"),
                role="platform_admin",
                college_id=None,
                is_active=True,
            ),
            "driver1": User(
                name="Driver Dave",
                email="driver-dave@example.edu",
                phone="+1-555-0101",
                password_hash=hash_password("DriverPassword123!"),
                role="driver",
                college_id=colleges["source"].id,
                is_active=True,
            ),
            "driver2": User(
                name="Driver Dan",
                email="driver-dan@example.edu",
                phone="+1-555-0102",
                password_hash=hash_password("DriverPassword123!"),
                role="driver",
                college_id=colleges["source"].id,
                is_active=True,
            ),
            "driver_other": User(
                name="Driver Oscar",
                email="driver-oscar@example.edu",
                phone="+1-555-0199",
                password_hash=hash_password("DriverPassword123!"),
                role="driver",
                college_id=colleges["other"].id,
                is_active=True,
            ),
            "driver_inactive": User(
                name="Driver Inactive",
                email="driver-inactive@example.edu",
                phone="+1-555-0103",
                password_hash=hash_password("DriverPassword123!"),
                role="driver",
                college_id=colleges["source"].id,
                is_active=False,
            ),
        }
        db.add_all(users.values())
        db.flush()

        res = Resource(
            college_id=colleges["source"].id,
            created_by_user_id=users["source_rep"].id,
            name="Lab Microscopes",
            category="Lab Equipment",
            condition="Good",
            quantity_total=10,
            quantity_available=6,
            quantity_reserved=4,
            unit="units",
            transfer_type="donation",
            status="active",
        )
        db.add(res)
        db.flush()

        req = Request(
            resource_id=res.id,
            requesting_college_id=colleges["dest"].id,
            requested_by_user_id=users["dest_rep"].id,
            reviewed_by_user_id=users["source_rep"].id,
            requested_quantity=4,
            approved_quantity=4,
            request_type="donation",
            status="in_progress",
            purpose="Biology labs",
        )
        db.add(req)
        db.flush()

        transfer = Transfer(
            request_id=req.id,
            resource_id=res.id,
            transfer_leg="requested_resource",
            source_college_id=colleges["source"].id,
            destination_college_id=colleges["dest"].id,
            quantity=4,
            status="preparing",
            dispute_status="none",
            created_by_user_id=users["source_rep"].id,
        )
        db.add(transfer)
        db.flush()

        history = TransferStatusHistory(
            transfer_id=transfer.id,
            changed_by_user_id=users["source_rep"].id,
            actor_type="user",
            previous_status=None,
            new_status="preparing",
            notes="Initial batch",
        )
        db.add(history)
        db.flush()

        user_ids = {k: u.id for k, u in users.items()}
        college_ids = {k: c.id for k, c in colleges.items()}
        transfer_id = transfer.id
        resource_id = res.id

    def override_db():
        session = sessions()
        try:
            yield session
        finally:
            session.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)

    tokens = {
        k: create_access_token(
            subject=str(user_ids[k]),
            role=users[k].role,
            college_id=users[k].college_id,
            settings=settings,
        )
        for k in users
    }

    ctx = {
        "client": client,
        "sessions": sessions,
        "user_ids": user_ids,
        "college_ids": college_ids,
        "tokens": tokens,
        "transfer_id": transfer_id,
        "resource_id": resource_id,
    }
    try:
        yield ctx
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def auth_hdr(ctx, user_key):
    return {"Authorization": f"Bearer {ctx['tokens'][user_key]}"}


# -------------------------------------------------------------
# 1. Driver Management Tests
# -------------------------------------------------------------

def test_driver_creation_success(driver_ctx):
    client = driver_ctx["client"]
    res = client.post(
        "/api/v1/colleges/me/drivers",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={
            "name": "Alex Courier",
            "email": "alex.courier@example.edu",
            "password": "SecurePassword123!",
            "phone": "+1-555-8888",
        },
    )
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["name"] == "Alex Courier"
    assert data["email"] == "alex.courier@example.edu"
    assert data["phone"] == "+1-555-8888"
    assert data["role"] == "driver"
    assert data["college_id"] == driver_ctx["college_ids"]["source"]
    assert data["is_active"] is True
    assert "password_hash" not in data

    # Verify password was hashed with Argon2id
    with driver_ctx["sessions"]() as session:
        created = session.get(User, data["id"])
        assert created is not None
        assert verify_password("SecurePassword123!", created.password_hash)


def test_driver_creation_duplicate_email_rejected(driver_ctx):
    client = driver_ctx["client"]
    res = client.post(
        "/api/v1/colleges/me/drivers",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={
            "name": "Duplicate Dave",
            "email": "driver-dave@example.edu",
            "password": "SecurePassword123!",
            "phone": "+1-555-9999",
        },
    )
    assert res.status_code == 409


def test_driver_listing_and_pagination(driver_ctx):
    client = driver_ctx["client"]
    res = client.get(
        "/api/v1/colleges/me/drivers?page=1&page_size=10",
        headers=auth_hdr(driver_ctx, "source_rep"),
    )
    assert res.status_code == 200
    data = res.json()["data"]
    items = data["items"]
    # Source college has driver1, driver2, driver_inactive
    emails = [d["email"] for d in items]
    assert "driver-dave@example.edu" in emails
    assert "driver-dan@example.edu" in emails
    assert "driver-inactive@example.edu" in emails
    assert "driver-oscar@example.edu" not in emails  # Isolation from other college


def test_driver_update_permitted_fields(driver_ctx):
    client = driver_ctx["client"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    res = client.patch(
        f"/api/v1/colleges/me/drivers/{driver1_id}",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"name": "Dave Updated", "phone": "+1-555-9999"},
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["name"] == "Dave Updated"
    assert data["phone"] == "+1-555-9999"


def test_driver_status_activation_deactivation(driver_ctx):
    client = driver_ctx["client"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # Deactivate
    res = client.patch(
        f"/api/v1/colleges/me/drivers/{driver1_id}/status",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"is_active": False},
    )
    assert res.status_code == 200
    assert res.json()["data"]["is_active"] is False

    # Reactivate
    res = client.patch(
        f"/api/v1/colleges/me/drivers/{driver1_id}/status",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"is_active": True},
    )
    assert res.status_code == 200
    assert res.json()["data"]["is_active"] is True


def test_unauthorized_driver_management_rejected(driver_ctx):
    client = driver_ctx["client"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # Driver cannot manage drivers
    res = client.post(
        "/api/v1/colleges/me/drivers",
        headers=auth_hdr(driver_ctx, "driver1"),
        json={
            "name": "Sub Driver",
            "email": "subdriver@example.edu",
            "password": "Password12345!",
        },
    )
    assert res.status_code == 403

    # Other college representative cannot manage Source college drivers (cross-college isolation)
    res = client.get(
        f"/api/v1/colleges/me/drivers/{driver1_id}",
        headers=auth_hdr(driver_ctx, "other_rep"),
    )
    assert res.status_code == 404

    res = client.patch(
        f"/api/v1/colleges/me/drivers/{driver1_id}",
        headers=auth_hdr(driver_ctx, "other_rep"),
        json={"name": "Hacked Name"},
    )
    assert res.status_code == 404


# -------------------------------------------------------------
# 2. Driver Assignment Tests
# -------------------------------------------------------------

def test_assign_driver_to_eligible_transfer_success(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    res = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver1_id},
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["assigned_driver_user_id"] == driver1_id

    # Verify audit history entry was logged
    history_res = client.get(
        f"/api/v1/transfers/{transfer_id}/history",
        headers=auth_hdr(driver_ctx, "source_rep"),
    )
    assert history_res.status_code == 200
    notes = [h["notes"] for h in history_res.json()["data"]["items"]]
    assert any("Driver assigned: Driver Dave" in (n or "") for n in notes)


def test_reassign_driver_success(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]
    driver2_id = driver_ctx["user_ids"]["driver2"]

    # First assignment
    client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver1_id},
    )

    # Reassign to driver 2
    res = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver2_id},
    )
    assert res.status_code == 200
    assert res.json()["data"]["assigned_driver_user_id"] == driver2_id

    # History should contain reassignment note
    history_res = client.get(
        f"/api/v1/transfers/{transfer_id}/history",
        headers=auth_hdr(driver_ctx, "source_rep"),
    )
    notes = [h["notes"] for h in history_res.json()["data"]["items"]]
    assert any("Driver reassigned to: Driver Dan" in (n or "") for n in notes)


def test_remove_driver_assignment_success(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # Assign
    client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver1_id},
    )

    # Remove assignment
    res = client.delete(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
    )
    assert res.status_code == 200
    assert res.json()["data"]["assigned_driver_user_id"] is None


def test_assign_inactive_driver_rejected(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver_inactive_id = driver_ctx["user_ids"]["driver_inactive"]

    res = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver_inactive_id},
    )
    assert res.status_code == 409


def test_cross_college_driver_assignment_rejected(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver_other_id = driver_ctx["user_ids"]["driver_other"]

    # Source rep tries to assign driver from another college
    res = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver_other_id},
    )
    assert res.status_code == 404


def test_destination_rep_cannot_assign_driver(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # Destination representative is not the source college rep
    res = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "dest_rep"),
        json={"driver_id": driver1_id},
    )
    assert res.status_code == 403


# -------------------------------------------------------------
# 3. Driver Operations (Pickup & Delivery Confirmation)
# -------------------------------------------------------------

def test_driver_assigned_transfers_listing_and_isolation(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # Assign transfer to driver1
    client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver1_id},
    )

    # Driver 1 queries assigned transfers
    res = client.get("/api/v1/driver/transfers", headers=auth_hdr(driver_ctx, "driver1"))
    assert res.status_code == 200
    items = res.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["id"] == transfer_id

    # Driver 1 queries single transfer details
    detail_res = client.get(
        f"/api/v1/driver/transfers/{transfer_id}", headers=auth_hdr(driver_ctx, "driver1")
    )
    assert detail_res.status_code == 200
    assert detail_res.json()["data"]["id"] == transfer_id

    # Driver 2 (not assigned) queries and gets 404
    detail_denied = client.get(
        f"/api/v1/driver/transfers/{transfer_id}", headers=auth_hdr(driver_ctx, "driver2")
    )
    assert detail_denied.status_code == 404

    # Driver 2 list is empty
    res2 = client.get("/api/v1/driver/transfers", headers=auth_hdr(driver_ctx, "driver2"))
    assert res2.status_code == 200
    assert len(res2.json()["data"]["items"]) == 0


def test_driver_pickup_and_delivery_lifecycle(driver_ctx):
    client = driver_ctx["client"]
    transfer_id = driver_ctx["transfer_id"]
    driver1_id = driver_ctx["user_ids"]["driver1"]

    # 1. Assign driver
    client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver1_id},
    )

    # 2. Driver confirms pickup
    pickup_res = client.post(
        f"/api/v1/driver/transfers/{transfer_id}/pickup",
        headers=auth_hdr(driver_ctx, "driver1"),
        json={"notes": "Loaded onto transport vehicle safely."},
    )
    assert pickup_res.status_code == 200
    pickup_data = pickup_res.json()["data"]
    assert pickup_data["status"] == "dispatched"
    assert pickup_data["pickup_or_delivery_date"] is not None

    # Cannot pickup again (invalid state: already dispatched)
    repeat_pickup = client.post(
        f"/api/v1/driver/transfers/{transfer_id}/pickup",
        headers=auth_hdr(driver_ctx, "driver1"),
    )
    assert repeat_pickup.status_code == 409

    # Cannot reassign once dispatched
    reassign_attempt = client.post(
        f"/api/v1/transfers/{transfer_id}/assign-driver",
        headers=auth_hdr(driver_ctx, "source_rep"),
        json={"driver_id": driver_ctx["user_ids"]["driver2"]},
    )
    assert reassign_attempt.status_code == 409

    # 3. Driver confirms delivery arrival
    deliver_res = client.post(
        f"/api/v1/driver/transfers/{transfer_id}/deliver",
        headers=auth_hdr(driver_ctx, "driver1"),
        json={"notes": "Arrived at destination campus loading dock."},
    )
    assert deliver_res.status_code == 200
    # Status remains dispatched awaiting receiving college inspection
    assert deliver_res.json()["data"]["status"] == "dispatched"

    # Repeated delivery arrival confirmation rejected
    repeat_deliver = client.post(
        f"/api/v1/driver/transfers/{transfer_id}/deliver",
        headers=auth_hdr(driver_ctx, "driver1"),
    )
    assert repeat_deliver.status_code == 409

    # 4. Receiving college representative inspects and confirms receipt
    receipt_res = client.post(
        f"/api/v1/transfers/{transfer_id}/receipt",
        headers=auth_hdr(driver_ctx, "dest_rep"),
        json={
            "quantity_received_good": 4,
            "quantity_damaged": 0,
            "quantity_missing": 0,
            "receipt_confirmation": "All 4 microscopes received in good order.",
        },
    )
    assert receipt_res.status_code == 200
    assert receipt_res.json()["data"]["status"] == "completed"

    # Verify inventory was cleanly deducted once without double-deduction
    with driver_ctx["sessions"]() as session:
        res_obj = session.get(Resource, driver_ctx["resource_id"])
        # Total was 10, 4 reserved; upon completed receipt: total = 6, reserved = 0
        assert res_obj.quantity_total == 6
        assert res_obj.quantity_reserved == 0
        assert res_obj.quantity_available == 6


def test_driver_cannot_access_platform_admin_or_rep_endpoints(driver_ctx):
    client = driver_ctx["client"]

    # Driver cannot view colleges list (platform admin only)
    res1 = client.get("/api/v1/colleges", headers=auth_hdr(driver_ctx, "driver1"))
    assert res1.status_code == 403

    # Driver cannot create resource (college rep only)
    res2 = client.post(
        "/api/v1/resources",
        headers=auth_hdr(driver_ctx, "driver1"),
        json={"name": "Forbidden", "category": "General", "condition": "New", "quantity_total": 1, "unit": "unit", "transfer_type": "donation"},
    )
    assert res2.status_code == 403

    # Driver cannot manage users
    res3 = client.get("/api/v1/colleges/me/users", headers=auth_hdr(driver_ctx, "driver1"))
    assert res3.status_code == 403
