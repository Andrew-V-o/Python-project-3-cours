from pathlib import Path
import shutil

import pytest
from fastapi.testclient import TestClient

import server


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    """Каждый тест получает собственную копию исходного CSV."""
    filepath = tmp_path / "students.csv"
    shutil.copyfile(ROOT / "data" / "students.csv", filepath)
    monkeypatch.setattr(server, "CSV_PATH", str(filepath))
    return filepath


@pytest.fixture
def client(dataset):
    with TestClient(server.app) as test_client:
        yield test_client


def find_student(client, student_id):
    response = client.get("/api/students")
    assert response.status_code == 200
    return next((item for item in response.json() if item["id"] == student_id), None)


def test_root_serves_frontend(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Учёт студентов и оценок" in response.text
    assert 'id="addForm"' in response.text


def test_get_students_returns_average_and_missing_marker(client):
    response = client.get("/api/students")
    assert response.status_code == 200
    students = response.json()
    assert len(students) == 6
    assert students[0] == {
        "id": 1,
        "name": "Иванов Иван",
        "average": 84.33,
        "grades": [78, 85, 90],
    }
    assert students[1]["grades"] == [65, 70, 0]
    assert students[3]["average"] == 95.0
    assert students[3]["grades"] == [100, 90, "-"]


def test_add_update_delete_persist_to_csv(client, dataset):
    response = client.post(
        "/api/students",
        json={"id": 6, "name": "Сидорова Мария", "grades": [95, None, 88]},
    )
    assert response.status_code == 200
    assert response.json() == {"message": "Добавлен"}
    added = find_student(client, 6)
    assert added["average"] == 91.5
    assert added["grades"] == [95, "-", 88]

    response = client.put("/api/students/6", json={"grades": [100, 90, 80]})
    assert response.status_code == 200
    assert response.json() == {"message": "Обновлено"}
    assert find_student(client, 6)["average"] == 90.0
    assert "6,Сидорова Мария,100,90,80" in dataset.read_text(encoding="utf-8")

    response = client.delete("/api/students/6")
    assert response.status_code == 200
    assert response.json() == {"message": "Удален"}
    assert find_student(client, 6) is None
    assert len(client.get("/api/students").json()) == 6


@pytest.mark.parametrize("grade", [-1, 101])
def test_post_rejects_grade_out_of_range(client, dataset, grade):
    before = dataset.read_bytes()
    response = client.post(
        "/api/students",
        json={"id": 6, "name": "Проверка диапазона", "grades": [grade]},
    )
    assert response.status_code == 422
    assert response.json()["detail"]
    assert dataset.read_bytes() == before
    assert find_student(client, 6) is None


@pytest.mark.parametrize("grade", [-1, 101])
def test_put_rejects_invalid_grade_and_keeps_data(client, dataset, grade):
    before = dataset.read_bytes()
    response = client.put("/api/students/1", json={"grades": [90, grade]})
    assert response.status_code == 422
    assert dataset.read_bytes() == before
    assert find_student(client, 1)["grades"] == [78, 85, 90]


def test_duplicate_id_returns_conflict(client):
    response = client.post(
        "/api/students",
        json={"id": 1, "name": "Дубликат", "grades": [50]},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Студент с ID 1 уже существует."}


def test_deleting_unknown_student_returns_not_found(client):
    response = client.delete("/api/students/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Студент с ID 999 не найден."}


def test_updating_unknown_student_returns_not_found(client):
    response = client.put("/api/students/999", json={"grades": [90]})
    assert response.status_code == 404
    assert response.json() == {"detail": "Студент с ID 999 не найден."}


def test_blank_name_is_rejected_by_domain_handler(client, dataset):
    before = dataset.read_bytes()
    response = client.post(
        "/api/students",
        json={"id": 6, "name": "   ", "grades": [90]},
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Имя студента не может быть пустым."}
    assert dataset.read_bytes() == before


def test_non_integer_grade_is_rejected_by_pydantic(client, dataset):
    before = dataset.read_bytes()
    response = client.post(
        "/api/students",
        json={"id": 6, "name": "Проверка типа", "grades": ["abc"]},
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "grades", 0]
    assert dataset.read_bytes() == before


def test_missing_required_field_is_rejected(client, dataset):
    before = dataset.read_bytes()
    response = client.post("/api/students", json={"id": 6, "grades": [90]})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "name"]
    assert dataset.read_bytes() == before
