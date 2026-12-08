from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models, schemas
from .database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Student Management REST API",
    description="CRUD, search and statistics for student records.",
    version="1.0.0",
)


def _get_or_404(db: Session, student_id: int) -> models.Student:
    student = db.get(models.Student, student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return student


def _commit_or_409(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "A student with this email or roll number already exists",
        )


STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def home():
    """Serves the web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["Health"])
def health():
    return {"message": "Student Management API is running", "docs": "/docs"}


# 1. Create student
@app.post("/students", response_model=schemas.StudentOut,
          status_code=status.HTTP_201_CREATED, tags=["Students"])
def create_student(payload: schemas.StudentCreate, db: Session = Depends(get_db)):
    student = models.Student(**payload.model_dump())
    db.add(student)
    _commit_or_409(db)
    db.refresh(student)
    return student


# 2. Get all students
@app.get("/students", response_model=List[schemas.StudentOut], tags=["Students"])
def get_all_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return db.query(models.Student).order_by(models.Student.id).offset(skip).limit(limit).all()


# 5. Search students (by roll number; `q` also matches name and email)
#    Declared before /students/{id} so it isn't shadowed.
@app.get("/students/search", response_model=List[schemas.StudentOut], tags=["Search"])
def search_students(
    roll_number: Optional[str] = Query(None, min_length=1, description="Full or partial roll number"),
    q: Optional[str] = Query(None, min_length=1, description="Matches roll number, name or email"),
    db: Session = Depends(get_db),
):
    if not roll_number and not q:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Provide 'roll_number' or 'q'")
    query = db.query(models.Student)
    if roll_number:
        query = query.filter(models.Student.roll_number.ilike(f"%{roll_number}%"))
    if q:
        like = f"%{q}%"
        query = query.filter(or_(
            models.Student.roll_number.ilike(like),
            models.Student.name.ilike(like),
            models.Student.email.ilike(like),
        ))
    return query.order_by(models.Student.id).all()


# 6. Total students and course-wise counts
@app.get("/students/stats", response_model=schemas.StatsOut, tags=["Statistics"])
def get_stats(db: Session = Depends(get_db)):
    rows = (
        db.query(models.Student.course, func.count(models.Student.id))
        .group_by(models.Student.course)
        .all()
    )
    counts = {course: count for course, count in rows}
    return {"total_students": sum(counts.values()), "course_wise_counts": counts}


# 3. Get student by ID
@app.get("/students/{student_id}", response_model=schemas.StudentOut, tags=["Students"])
def get_student(student_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, student_id)


# 4a. Update student
@app.put("/students/{student_id}", response_model=schemas.StudentOut, tags=["Students"])
def update_student(student_id: int, payload: schemas.StudentUpdate,
                   db: Session = Depends(get_db)):
    student = _get_or_404(db, student_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(student, field, value)
    _commit_or_409(db)
    db.refresh(student)
    return student


# 4b. Delete student
@app.delete("/students/{student_id}", tags=["Students"])
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = _get_or_404(db, student_id)
    db.delete(student)
    db.commit()
    return {"message": f"Student {student_id} deleted successfully"}
