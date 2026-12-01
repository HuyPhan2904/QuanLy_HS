"""Kiểm thử tự động cho app.services.grade_validation."""

import unittest
from decimal import Decimal

from app.services.grade_validation import (
    GradeValidationError,
    STATUS_ABSENT_WAITING_MAKEUP,
    validate_grade_entry,
    validate_grade_score,
    validate_gradebook_entries,
)


class TestValidateGradeScore(unittest.TestCase):
    def test_accepts_valid_scores(self):
        self.assertEqual(validate_grade_score(8), Decimal("8"))
        self.assertEqual(validate_grade_score("8.5"), Decimal("8.5"))
        self.assertEqual(validate_grade_score("8,55"), Decimal("8.55"))
        self.assertEqual(validate_grade_score("10.00"), Decimal("10.00"))
        self.assertEqual(validate_grade_score("0"), Decimal("0"))

    def test_allows_empty_for_temporary_save(self):
        self.assertIsNone(validate_grade_score(None, allow_empty=True))
        self.assertIsNone(validate_grade_score("   ", allow_empty=True))

    def test_rejects_empty_for_official_save(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_score("", allow_empty=False)
        self.assertEqual(context.exception.code, "EMPTY_SCORE")

    def test_rejects_score_above_ten(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_score("10.01")
        self.assertEqual(context.exception.code, "GRADE_ABOVE_MAX")
        self.assertIn("vượt quá thang điểm", str(context.exception))

    def test_rejects_score_below_zero(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_score("-0.5")
        self.assertEqual(context.exception.code, "GRADE_BELOW_MIN")

    def test_rejects_more_than_two_decimal_places_without_rounding(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_score("8.556")
        self.assertEqual(context.exception.code, "TOO_MANY_DECIMAL_PLACES")

    def test_rejects_invalid_values(self):
        for value in ("abc", True, "NaN", "Infinity", "1,000.5"):
            with self.subTest(value=value):
                with self.assertRaises(GradeValidationError):
                    validate_grade_score(value)
        self.assertIsNone(
            validate_grade_entry(
                None,
                status=STATUS_ABSENT_WAITING_MAKEUP,
                is_official=False,
            )
        )

    def test_absent_waiting_makeup_blocks_official_save(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_entry(
                None,
                status=STATUS_ABSENT_WAITING_MAKEUP,
                is_official=True,
            )
        self.assertEqual(context.exception.code, "WAITING_MAKEUP_EXAM")

    def test_absent_status_cannot_contain_score(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_entry(
                7.5,
                status=STATUS_ABSENT_WAITING_MAKEUP,
                is_official=False,
            )
        self.assertEqual(context.exception.code, "SCORE_WITH_ABSENT_STATUS")

    def test_exemption_status_is_not_supported(self):
        with self.assertRaises(GradeValidationError) as context:
            validate_grade_entry(None, status="MIEN_THI", is_official=False)
        self.assertEqual(context.exception.code, "INVALID_GRADE_STATUS")

    def test_makeup_score_uses_the_original_score_cell(self):
        self.assertEqual(
            validate_grade_entry("7.5", status=None, is_official=False),
            Decimal("7.5"),
        )


class TestValidateGradebookEntries(unittest.TestCase):
    def test_waiting_makeup_blocks_official_save(self):
        entries = [
            {"score": 8.5},
            {"score": None, "status": STATUS_ABSENT_WAITING_MAKEUP},
        ]
        with self.assertRaises(GradeValidationError) as context:
            validate_gradebook_entries(entries, is_official=True)
        self.assertIn("Ô điểm thứ 2", str(context.exception))

    def test_complete_entries_are_accepted_for_official_save(self):
        entries = [
            {"score": 8.5},
            {"score": "9,25"},
            {"score": 10},
        ]
        self.assertIsNone(validate_gradebook_entries(entries, is_official=True))

    def test_temporary_save_accepts_blank_cells(self):
        entries = [{"score": 8.5}, {"score": None}, {"score": ""}]
        self.assertIsNone(validate_gradebook_entries(entries, is_official=False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
