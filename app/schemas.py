from typing import Dict, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    roll_number: str = Field(..., min_length=1, max_length=30)
    course: str = Field(..., min_length=1, max_length=100)


class StudentUpdate(BaseModel):
    """All fields optional so PUT/PATCH can update only what is sent."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    roll_number: Optional[str] = Field(None, min_length=1, max_length=30)
    course: Optional[str] = Field(None, min_length=1, max_length=100)


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    roll_number: str
    course: str


class StatsOut(BaseModel):
    total_students: int
    course_wise_counts: Dict[str, int]
