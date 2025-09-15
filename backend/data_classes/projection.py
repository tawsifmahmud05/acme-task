from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from typing import TYPE_CHECKING
from .base import Base

if TYPE_CHECKING:
    from .camera import Camera
    from .undistortion import Undistortion
    from .source_points import SourcePoints
    from .destination_points import DestinationPoints


class Projection(Base):
    __tablename__ = "projections"

    # Columns
    projection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    camera_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cameras.camera_id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(default="Projection 1")
    order_index: Mapped[int] = mapped_column(default=1)

    # Relationships
    camera: Mapped["Camera"] = relationship(back_populates="projections")
    undistortion: Mapped["Undistortion"] = relationship(back_populates="projection", cascade="delete", uselist=False)
    source_points: Mapped[list["SourcePoints"]] = relationship(back_populates="projection", cascade="delete")
    destination_points: Mapped[list["DestinationPoints"]] = relationship(back_populates="projection", cascade="delete")

    def __init__(self, camera_id: uuid.UUID, name: str = "Projection 1", order_index: int = 1):
        self.camera_id = camera_id
        self.name = name
        self.order_index = order_index




