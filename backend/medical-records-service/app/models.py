"""Tablas de medicore_records. El texto clínico no sale de esta base."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class RecordRow(Base):
    __tablename__ = "medical_records"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    patient_id: Mapped[UUID] = mapped_column(unique=True)
    patient_code: Mapped[str] = mapped_column(String(16))
    patient_name: Mapped[str] = mapped_column(String(160))
    responsible_doctor_id: Mapped[UUID] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class EntryRow(Base):
    __tablename__ = "record_entries"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    record_id: Mapped[UUID] = mapped_column()
    author_id: Mapped[UUID] = mapped_column()
    note: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SymptomRow(Base):
    __tablename__ = "symptoms"

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    entry_id: Mapped[UUID] = mapped_column()
    position: Mapped[int] = mapped_column(Integer())
    text: Mapped[str] = mapped_column(String(200))


class DiagnosisRow(Base):
    __tablename__ = "diagnoses"

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    entry_id: Mapped[UUID] = mapped_column()
    position: Mapped[int] = mapped_column(Integer())
    text: Mapped[str] = mapped_column(String(200))


class GrantRow(Base):
    __tablename__ = "record_access"

    record_id: Mapped[UUID] = mapped_column(primary_key=True)
    doctor_id: Mapped[UUID] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(10))
    source: Mapped[str] = mapped_column(String(40))
    appointment_id: Mapped[UUID | None] = mapped_column()


class PendingGrantRow(Base):
    __tablename__ = "pending_access"

    patient_id: Mapped[UUID] = mapped_column(primary_key=True)
    doctor_id: Mapped[UUID] = mapped_column(primary_key=True)
    appointment_id: Mapped[UUID] = mapped_column(primary_key=True)


class AccessAuditRow(Base):
    __tablename__ = "access_audit"

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    actor_id: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(40))
    resource: Mapped[str] = mapped_column(String(80))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OutboxRow(Base):
    __tablename__ = "outbox"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    event_id: Mapped[UUID] = mapped_column(unique=True)
    event_type: Mapped[str] = mapped_column(String(80))
    body: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProcessedEventRow(Base):
    __tablename__ = "processed_events"

    event_id: Mapped[UUID] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(80))
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
