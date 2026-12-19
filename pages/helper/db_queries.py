
import os
import sqlite3
from datetime import datetime, timezone

from sqlmodel import create_engine, Session, select

from pages.helper.data_models import RegisteredCases, PublicSubmissions


sqlite_url = "sqlite:///sqlite_database.db"

engine = create_engine(
    sqlite_url,
    connect_args={"check_same_thread": False}
)


# Status values used by older and newer parts of the application.
_NOT_FOUND_STATUSES = ("NF", "NOT FOUND", "NOT_FOUND", "NOTFOUND")
_FOUND_STATUSES = ("F", "FOUND")


def _normalised_status_column(column):
    from sqlalchemy import func
    return func.upper(func.trim(column))


def _status_values(status):
    value = str(status or "").strip().upper()
    if value in ("ALL",):
        return list(_NOT_FOUND_STATUSES + _FOUND_STATUSES)
    if value in ("NF", "NOT FOUND", "NOT_FOUND", "NOTFOUND"):
        return list(_NOT_FOUND_STATUSES)
    if value in ("F", "FOUND"):
        return list(_FOUND_STATUSES)
    return [value]


# --------------------------------------------------
# DATETIME HELPER
# --------------------------------------------------

def make_timezone_aware(value):
    """Convert datetime values into timezone-aware UTC datetimes."""

    if value is None:
        return datetime.now(timezone.utc)

    if isinstance(value, str):
        value = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


# --------------------------------------------------
# DATABASE CREATION
# --------------------------------------------------

def create_db():

    RegisteredCases.__table__.create(engine, checkfirst=True)
    PublicSubmissions.__table__.create(engine, checkfirst=True)

    _migrate_db()


def _migrate_db():
    """Add new columns to existing tables without deleting data."""

    new_columns = [
        ("registeredcases", "complainant_email", "TEXT"),
        ("registeredcases", "city", "TEXT"),
        ("registeredcases", "description", "TEXT"),
    ]

    try:
        with sqlite3.connect("sqlite_database.db") as con:

            cursor = con.cursor()

            for table, column, col_type in new_columns:

                cursor.execute(f"PRAGMA table_info({table})")

                existing_columns = [
                    row[1] for row in cursor.fetchall()
                ]

                if column not in existing_columns:

                    cursor.execute(
                        f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"
                    )

            con.commit()

    except Exception as e:
        print(f"Database migration error: {e}")
        raise


# --------------------------------------------------
# REGISTER NEW MISSING PERSON CASE
# --------------------------------------------------

def register_new_case(new_case_details):
    """Register a new missing-person case."""

    try:

        if isinstance(new_case_details, RegisteredCases):
            new_case = new_case_details

        else:

            if hasattr(new_case_details, "model_dump"):
                new_case_details = new_case_details.model_dump()

            elif hasattr(new_case_details, "dict"):
                new_case_details = new_case_details.dict()

            new_case = RegisteredCases(**new_case_details)

        # Fix timezone
        new_case.submitted_on = make_timezone_aware(
            new_case.submitted_on
        )

        with Session(engine) as session:

            session.add(new_case)
            session.commit()
            session.refresh(new_case)

        return True

    except Exception as e:
        print(f"Error registering case: {e}")
        raise


# --------------------------------------------------
# FETCH REGISTERED CASES
# --------------------------------------------------

def fetch_registered_cases(submitted_by: str = None, status: str = "All"):
    """Fetch registered cases, accepting both NF/F and Not Found/Found."""
    statuses = _status_values(status)
    with Session(engine) as session:
        query = select(
            RegisteredCases.id,
            RegisteredCases.name,
            RegisteredCases.age,
            RegisteredCases.status,
            RegisteredCases.last_seen,
            RegisteredCases.matched_with,
        ).where(_normalised_status_column(RegisteredCases.status).in_(statuses))
        if submitted_by and str(submitted_by).strip().lower() not in ("admin", "administrator"):
            query = query.where(RegisteredCases.submitted_by == submitted_by)
        return session.exec(query).all()


def fetch_public_cases(train_data: bool, status: str = "NF"):
    """Fetch public submissions; training mode returns only ID and face mesh."""
    statuses = _status_values(status)
    with Session(engine) as session:
        if train_data:
            query = select(
                PublicSubmissions.id,
                PublicSubmissions.face_mesh,
            ).where(_normalised_status_column(PublicSubmissions.status).in_(statuses))
            return session.exec(query).all()

        return session.exec(select(PublicSubmissions)).all()


def get_not_confirmed_registered_cases(submitted_by: str = None):
    """Return all pending registered cases for admins, or a user's own cases."""
    with Session(engine) as session:
        query = select(RegisteredCases).where(
            _normalised_status_column(RegisteredCases.status).in_(_NOT_FOUND_STATUSES)
        )
        if submitted_by and str(submitted_by).strip().lower() not in ("admin", "administrator"):
            query = query.where(RegisteredCases.submitted_by == submitted_by)
        return session.exec(query).all()


def get_training_data(submitted_by: str = None):
    """Return pending registered face meshes; admin can retrieve all cases."""
    with Session(engine) as session:
        query = select(RegisteredCases.id, RegisteredCases.face_mesh).where(
            _normalised_status_column(RegisteredCases.status).in_(_NOT_FOUND_STATUSES)
        )
        if submitted_by and str(submitted_by).strip().lower() not in ("admin", "administrator"):
            query = query.where(RegisteredCases.submitted_by == submitted_by)
        return session.exec(query).all()


def get_matchable_registered_cases(status: str = "NF"):
    """Return pending registered case IDs and face meshes for matching."""
    statuses = _status_values(status)
    with Session(engine) as session:
        query = select(
            RegisteredCases.id,
            RegisteredCases.face_mesh,
        ).where(_normalised_status_column(RegisteredCases.status).in_(statuses))
        return session.exec(query).all()


def get_matchable_public_cases(status: str = "NF"):
    """Return pending public submission IDs and face meshes for matching."""
    return fetch_public_cases(train_data=True, status=status)


def new_public_case(public_case_details: PublicSubmissions):
    """Save a new public submission with timezone-aware datetime."""

    try:

        if not isinstance(public_case_details, PublicSubmissions):

            if hasattr(public_case_details, "model_dump"):
                public_case_details = public_case_details.model_dump()

            elif hasattr(public_case_details, "dict"):
                public_case_details = public_case_details.dict()

            public_case_details = PublicSubmissions(**public_case_details)

        # Fix timezone before inserting
        public_case_details.submitted_on = make_timezone_aware(
            public_case_details.submitted_on
        )

        with Session(engine) as session:

            session.add(public_case_details)
            session.commit()
            session.refresh(public_case_details)

        return True

    except Exception as e:
        print(f"Error creating public case: {e}")
        raise


# --------------------------------------------------
# GET PUBLIC CASE DETAILS
# --------------------------------------------------

def get_public_case_detail(case_id: str):

    with Session(engine) as session:

        result = session.exec(
            select(
                PublicSubmissions.location,
                PublicSubmissions.submitted_by,
                PublicSubmissions.mobile,
                PublicSubmissions.birth_marks,
            ).where(PublicSubmissions.id == case_id)
        ).all()

        return result


# --------------------------------------------------
# GET REGISTERED CASE DETAILS
# --------------------------------------------------

def get_registered_case_detail(case_id: str):

    with Session(engine) as session:

        result = session.exec(
            select(
                RegisteredCases.name,
                RegisteredCases.complainant_mobile,
                RegisteredCases.complainant_email,
                RegisteredCases.age,
                RegisteredCases.last_seen,
                RegisteredCases.birth_marks,
            ).where(RegisteredCases.id == case_id)
        ).all()

        return result


# --------------------------------------------------
# LIST PUBLIC CASES
# --------------------------------------------------

def list_public_cases():

    with Session(engine) as session:

        result = session.exec(
            select(PublicSubmissions)
        ).all()

        return result


# --------------------------------------------------
# UPDATE FOUND STATUS
# --------------------------------------------------

def update_found_status(register_case_id: str, public_case_id: str):

    with Session(engine) as session:

        registered_case_details = session.exec(
            select(RegisteredCases)
            .where(RegisteredCases.id == str(register_case_id))
        ).one()

        public_case_details = session.exec(
            select(PublicSubmissions)
            .where(PublicSubmissions.id == str(public_case_id))
        ).one()

        registered_case_details.status = "F"
        registered_case_details.matched_with = str(public_case_id)

        public_case_details.status = "F"

        session.add(registered_case_details)
        session.add(public_case_details)

        session.commit()


# --------------------------------------------------
# REGISTERED CASE COUNTS
# --------------------------------------------------

def get_registered_cases_count(submitted_by: str, status: str):

    with Session(engine) as session:

        result = session.exec(
            select(RegisteredCases)
            .where(RegisteredCases.submitted_by == submitted_by)
            .where(RegisteredCases.status == status)
        ).all()

        return result


# --------------------------------------------------
# CITY-WISE CASE COUNTS
# --------------------------------------------------

def get_case_counts_by_city():
    """Return city-wise found and not-found case counts."""

    with Session(engine) as session:

        result = session.exec(
            select(
                RegisteredCases.city,
                RegisteredCases.status
            )
        ).all()

    counts = {}

    for city, status in result:

        city = city or "Unknown"

        if city not in counts:
            counts[city] = {
                "found": 0,
                "not_found": 0
            }

        if status == "F":
            counts[city]["found"] += 1

        else:
            counts[city]["not_found"] += 1

    return counts


# --------------------------------------------------
# DELETE REGISTERED CASE
# --------------------------------------------------

def delete_registered_case(case_id: str):

    with Session(engine) as session:

        case = session.exec(
            select(RegisteredCases)
            .where(RegisteredCases.id == case_id)
        ).one()

        session.delete(case)
        session.commit()

    image_path = f"./resources/{case_id}.jpg"

    if os.path.exists(image_path):
        os.remove(image_path)


# --------------------------------------------------
# UPDATE REGISTERED CASE
# --------------------------------------------------

def update_registered_case(case_id: str, fields: dict):

    try:

        with Session(engine) as session:

            case = session.exec(
                select(RegisteredCases)
                .where(RegisteredCases.id == case_id)
            ).one()

            for key, value in fields.items():

                if not hasattr(RegisteredCases, key):
                    continue

                if key == "submitted_on":
                    value = make_timezone_aware(value)

                setattr(case, key, value)

            session.add(case)
            session.commit()

        return True

    except Exception as e:
        print(f"Error updating registered case: {e}")
        raise


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    create_db()

    result = fetch_public_cases(
        train_data=False,
        status="NF"
    )

    print(result)
