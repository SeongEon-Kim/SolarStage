import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=gen_uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    documents: Mapped[list["Document"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=gen_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"))
    filename: Mapped[str] = mapped_column(String)
    file_path: Mapped[str] = mapped_column(String)
    doc_type: Mapped[str] = mapped_column(String, default="syllabus")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    parsed_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    session: Mapped["Session"] = relationship(back_populates="documents")
    extract: Mapped["SyllabusExtract | None"] = relationship(back_populates="document", uselist=False, cascade="all, delete-orphan")
    evidence_entries: Mapped[list["EvidenceIndex"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class SyllabusExtract(Base):
    __tablename__ = "syllabus_extracts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=gen_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), unique=True)
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    document: Mapped["Document"] = relationship(back_populates="extract")


class EvidenceIndex(Base):
    __tablename__ = "evidence_index"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=gen_uuid)
    evidence_ref: Mapped[str] = mapped_column(String, unique=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    page: Mapped[int | None] = mapped_column(nullable=True)
    quote: Mapped[str | None] = mapped_column(Text, nullable=True)
    field: Mapped[str | None] = mapped_column(String, nullable=True)
    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    document: Mapped["Document"] = relationship(back_populates="evidence_entries")
