import pytest
from lab.errors import ValidationError
from lab.models import Student


def test_student_average_calculation():
    s = Student(id=1, name="Тест", grades=[100, 90, None])
    assert s.average == 95.0


def test_student_average_empty_grades():
    s = Student(id=2, name="Тест 2", grades=[None, None])
    assert s.average == 0.0


def test_student_average_no_grades():
    s = Student(id=3, name="Тест 3", grades=[])
    assert s.average == 0.0


@pytest.mark.parametrize("grade", [-1, 101])
def test_student_rejects_invalid_grade(grade):
    with pytest.raises(ValidationError):
        Student(id=4, name="Тест 4", grades=[grade])
