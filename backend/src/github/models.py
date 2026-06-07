"""
ASSIST OS — GitHub Domain Models (v3.0)
SQLAlchemy 2.0 strict-typed schema for repository metadata persistence.
Uses JSONB for dynamic API payload storage (schema-resilient).
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from src.core.database import Base


class Repository(Base):
    """
    Persists GitHub repository metadata and raw API payloads.
    JSONB column absorbs deeply nested, schema-unstable API responses
    without requiring schema migrations for every GitHub API change.
    """
    __tablename__ = "repository"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
        comment="FK to user — not enforced at DB level to allow standalone nodes",
    )
    repo_url: Mapped[str] = mapped_column(
        String(512), unique=True, nullable=False,
        comment="Canonical GitHub HTTPS URL used for git clone operations",
    )
    full_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True,
        comment="owner/repo format, e.g. torvalds/linux",
    )
    default_branch: Mapped[str] = mapped_column(
        String(128), nullable=False, default="main"
    )
    primary_language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    stars: Mapped[int] = mapped_column(default=0)
    is_private: Mapped[bool] = mapped_column(default=False)
    is_indexed: Mapped[bool] = mapped_column(
        default=False,
        comment="True once source code has been chunked and embedded into ChromaDB",
    )
    index_status: Mapped[str] = mapped_column(
        String(32), default="pending",
        comment="pending | indexing | complete | failed",
    )
    metadata_payload: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Raw GitHub API response. JSONB allows deep key queries without schema migrations.",
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="Staleness timestamp — agents re-sync if > threshold",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    chunks: Mapped[list["RepositoryChunk"]] = relationship(
        "RepositoryChunk", back_populates="repository", cascade="all, delete-orphan"
    )

    # GIN index on JSONB for fast key/value lookups on metadata
    __table_args__ = (
        Index("ix_repository_metadata_gin", "metadata_payload", postgresql_using="gin"),
    )


class RepositoryChunk(Base):
    """
    Tracks file chunks that have been embedded and stored in ChromaDB.
    Links ChromaDB vector IDs back to their source repository and file path.
    """
    __tablename__ = "repository_chunk"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )
    chroma_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False,
        comment="ChromaDB document ID for direct retrieval",
    )
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    chunk_index: Mapped[int] = mapped_column(default=0)
    token_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    repository: Mapped["Repository"] = relationship(
        "Repository", back_populates="chunks"
    )
