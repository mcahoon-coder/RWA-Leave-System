from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Float, Date, DateTime, Enum, ForeignKey, Text
from flask_login import UserMixin
from datetime import datetime
import enum

class Base(DeclarativeBase):
    pass

class Role(enum.Enum):
    admin = "admin"
    employee = "employee"

class RequestStatus(enum.Enum):
    pending = "pending"
    approved = "approved"
    disapproved = "disapproved"
    cancelled = "cancelled"

class RequestMode(enum.Enum):
    hourly = "hourly"
    day = "day"

class User(Base, UserMixin):
    __tablename__ = "user"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.employee, nullable=False)
    annual_hours: Mapped[float] = mapped_column(Float, default=0.0)
    sick_hours: Mapped[float] = mapped_column(Float, default=0.0)
    prefs_json: Mapped[str] = mapped_column(Text, default="{}")
    requests: Mapped[list["LeaveRequest"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class LeaveRequest(Base):
    __tablename__ = "leave_request"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), default="annual")
    mode: Mapped[RequestMode] = mapped_column(Enum(RequestMode), default=RequestMode.hourly)
    start_date: Mapped[Date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Date] = mapped_column(Date, nullable=False)
    hours: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[RequestStatus] = mapped_column(Enum(RequestStatus), default=RequestStatus.pending)
    created_at: Mapped[DateTime] = mapped_column(DateTime, default=datetime.utcnow)
    decided_at: Mapped[DateTime | None] = mapped_column(DateTime, nullable=True)
    user: Mapped["User"] = relationship(back_populates="requests")
