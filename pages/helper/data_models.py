
from uuid import uuid4
from datetime import datetime, timezone

from sqlmodel import Field, create_engine, SQLModel


def get_current_utc_time():
    return datetime.now(timezone.utc)


class PublicSubmissions(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}

    id: str = Field(
        primary_key=True,
        default_factory=lambda: str(uuid4()),
        nullable=False
    )

    submitted_by: str = Field(max_length=128, nullable=True)
    face_mesh: str = Field(nullable=False)
    location: str = Field(max_length=128, nullable=True)
    mobile: str = Field(max_length=10, nullable=False)
    email: str = Field(max_length=64, nullable=True)
    status: str = Field(max_length=16, nullable=False)
    birth_marks: str = Field(max_length=512, nullable=True)

    submitted_on: datetime = Field(
        default_factory=get_current_utc_time,
        nullable=False
    )


class RegisteredCases(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}

    id: str = Field(
        primary_key=True,
        default_factory=lambda: str(uuid4()),
        nullable=False
    )

    submitted_by: str = Field(max_length=64, nullable=False)
    name: str = Field(max_length=128, nullable=False)
    father_name: str = Field(max_length=128, nullable=True)
    age: str = Field(max_length=8, nullable=True)

    complainant_name: str = Field(max_length=128)
    complainant_mobile: str = Field(max_length=10, nullable=True)
    complainant_email: str = Field(
        max_length=128,
        nullable=True,
        default=None
    )

    adhaar_card: str = Field(max_length=12)
    last_seen: str = Field(max_length=64)
    address: str = Field(max_length=512)
    city: str = Field(max_length=64, nullable=True, default=None)
    description: str = Field(max_length=1024, nullable=True, default=None)

    face_mesh: str = Field(nullable=False)

    submitted_on: datetime = Field(
        default_factory=get_current_utc_time,
        nullable=False
    )

    status: str = Field(max_length=16, nullable=False)
    birth_marks: str = Field(max_length=512)
    matched_with: str = Field(nullable=True)


if __name__ == "__main__":
    sqlite_url = "sqlite:///sqlite_database.db"
    engine = create_engine(sqlite_url)

    SQLModel.metadata.create_all(engine)

    print("Database tables created successfully!")
