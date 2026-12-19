
from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Category = Literal['Technical', 'Billing', 'General']
Priority = Literal['Low', 'Medium', 'High']
Status = Literal['Open', 'In Progress', 'Resolved', 'Closed']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class UserRegister(StrictModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator('name')
    @classmethod
    def name_required(cls, value):
        if not value.strip():
            raise ValueError('Name cannot be empty')
        return value.strip()


class UserLogin(StrictModel):
    email: EmailStr
    password: str


class TicketCreate(StrictModel):
    title: str
    description: str
    category: Category
    priority: Priority

    @field_validator('title', 'description')
    @classmethod
    def required_text(cls, value):
        if not value.strip():
            raise ValueError('Field cannot be empty')
        return value.strip()


class TicketUpdate(TicketCreate):
    pass


class TicketPatch(StrictModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[Category] = None
    priority: Optional[Priority] = None

    @field_validator('title', 'description')
    @classmethod
    def nonempty(cls, value):
        if value is not None and not value.strip():
            raise ValueError('Field cannot be empty')
        return value.strip() if value is not None else None


class AdminTicketPatch(StrictModel):
    status: Optional[Status] = None
    priority: Optional[Priority] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: Category
    priority: Priority
    status: Status
    user_id: int
    created_at: datetime
    updated_at: datetime


class DashboardResponse(BaseModel):
    user_id: int
    user_name: str
    welcome_message: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: List[TicketResponse]


class AdminDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int


class AdminTicketResponse(TicketResponse):
    owner: UserResponse
