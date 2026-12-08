# Student Management REST API

Built with **FastAPI + SQLAlchemy + SQLite**.

## Setup
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs for interactive Swagger UI.
The SQLite file `students.db` is created automatically on first run.

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| POST | `/students` | Create student (name, email, roll_number, course) |
| GET | `/students` | Get all students (`skip`, `limit` optional) |
| GET | `/students/{id}` | Get student by ID |
| PUT | `/students/{id}` | Update student (send only fields to change) |
| DELETE | `/students/{id}` | Delete student |
| GET | `/students/search?roll_number=CS0` | Search by roll number (partial match) |
| GET | `/students/stats` | Total students + course-wise counts |

## Example
```bash
curl -X POST http://127.0.0.1:8000/students \
  -H "Content-Type: application/json" \
  -d '{"name":"Asha","email":"asha@example.com","roll_number":"CS001","course":"CSE"}'
```

## Tests
```bash
pytest tests_api.py -v
```

## Using MySQL instead
`pip install pymysql` and change `DATABASE_URL` in `app/database.py`:
`mysql+pymysql://user:password@localhost:3306/students_db`
