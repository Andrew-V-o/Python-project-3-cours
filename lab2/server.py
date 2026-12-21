from threading import Lock
from typing import Annotated, List, Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from lab.errors import (
    CSVFormatError,
    DuplicateIdError,
    StudentAppError,
    StudentNotFoundError,
    ValidationError,
)
from lab.io_utils import load_students_from_csv, save_students_to_csv
from lab.processing import add_student, remove_student, update_student_grades


app = FastAPI(title="Учёт студентов и оценок", version="1.1.0")
CSV_PATH = "data/students.csv"
CSV_LOCK = Lock()

Grade = Optional[Annotated[int, Field(ge=0, le=100)]]


class StudentIn(BaseModel):
    id: int
    name: str
    grades: List[Grade] = Field(default_factory=list)


class GradesIn(BaseModel):
    grades: List[Grade]


ERROR_STATUSES = (
    (DuplicateIdError, 409),
    (StudentNotFoundError, 404),
    (ValidationError, 422),
    (CSVFormatError, 422),
)


@app.exception_handler(StudentAppError)
async def student_error_handler(request: Request, exc: StudentAppError) -> JSONResponse:
    status_code = 500
    for error_type, code in ERROR_STATUSES:
        if isinstance(exc, error_type):
            status_code = code
            break
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


@app.get("/api/students")
def get_students():
    with CSV_LOCK:
        students = load_students_from_csv(CSV_PATH)
    return [
        {
            "id": student.id,
            "name": student.name,
            "average": student.average,
            "grades": [grade if grade is not None else "-" for grade in student.grades],
        }
        for student in students
    ]


@app.post("/api/students")
def add_student_api(student: StudentIn):
    with CSV_LOCK:
        students = load_students_from_csv(CSV_PATH)
        add_student(students, student.id, student.name, student.grades)
        save_students_to_csv(CSV_PATH, students)
    return {"message": "Добавлен"}


@app.put("/api/students/{sid}")
def update_grades(sid: int, data: GradesIn):
    with CSV_LOCK:
        students = load_students_from_csv(CSV_PATH)
        update_student_grades(students, sid, data.grades)
        save_students_to_csv(CSV_PATH, students)
    return {"message": "Обновлено"}


@app.delete("/api/students/{sid}")
def delete_student(sid: int):
    with CSV_LOCK:
        students = load_students_from_csv(CSV_PATH)
        remove_student(students, sid)
        save_students_to_csv(CSV_PATH, students)
    return {"message": "Удален"}


@app.get("/", response_class=HTMLResponse)
def get_frontend():
    with open("index.html", "r", encoding="utf-8") as file:
        return file.read()
