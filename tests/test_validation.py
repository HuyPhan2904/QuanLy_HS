from decimal import Decimal
import pytest
from app.services.grade_validation import GradeValidationError, validate_grade_score, validate_grade_columns

@pytest.mark.parametrize("raw, expected", [(0,Decimal("0")), (10,Decimal("10")), ("8.2",Decimal("8.2")),
    ("8,5",Decimal("8.5")), (" 6.0 ",Decimal("6.0")), ("",None), (None,None)])
def test_valid_score_values(raw, expected):
    assert validate_grade_score(raw) == expected

@pytest.mark.parametrize("raw", [True, False, "abc", "NaN", "Infinity", "-Infinity", -0.1, 10.1, "1.234", "1,2.3", "8.25", "6.00"])
def test_invalid_score_values_are_rejected(raw):
    with pytest.raises(GradeValidationError): validate_grade_score(raw)

def test_empty_score_rejected_when_required():
    with pytest.raises(GradeValidationError) as exc: validate_grade_score(" ", allow_empty=False)
    assert exc.value.code == "EMPTY_SCORE"

@pytest.mark.parametrize("counts", [(0,1),(1,0)])
def test_required_column_types_cannot_be_zero(counts):
    with pytest.raises((ValueError, GradeValidationError)):
        validate_grade_columns(*counts)
        
def test_column_count_boundaries_are_accepted():
    validate_grade_columns(1,1); validate_grade_columns(5,3)
