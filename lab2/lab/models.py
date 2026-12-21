from dataclasses import dataclass, field
from typing import List, Optional

from lab.errors import ValidationError


def validate_grades(grades: List[Optional[int]]) -> None:
    """Проверяет, что каждая оценка — целое число от 0 до 100 или None."""
    for grade in grades:
        if grade is None:
            continue
        if isinstance(grade, bool) or not isinstance(grade, int):
            raise ValidationError("Оценка должна быть целым числом от 0 до 100 или None.")
        if not 0 <= grade <= 100:
            raise ValidationError(f"Оценка {grade} вне диапазона 0..100.")


@dataclass
class Student:
    id: int
    name: str
    grades: List[Optional[int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_grades(self.grades)

    @property
    def average(self) -> float:
        """Возвращает средний балл по существующим оценкам.
         Если оценок нет или все пустые, возвращает 0.0.
        """
        valid_grades = [g for g in self.grades if g is not None]
        if not valid_grades:
            return 0.0
        return round(sum(valid_grades) / len(valid_grades), 2)
