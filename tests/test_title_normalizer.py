import unittest

from src.normalizer.title import (
    PositionTitleValidationError,
    position_title_for_size,
    position_title_ukr_for_size,
)
from src.prom_contract import POSITION_TITLE_INPUT_MAX_LENGTH, POSITION_TITLE_UKR_INPUT_MAX_LENGTH


class TitleNormalizerTests(unittest.TestCase):
    def test_accepts_position_title_when_appended_size_fits_prom_limit(self):
        self.assertEqual(
            position_title_for_size("А" * POSITION_TITLE_INPUT_MAX_LENGTH, "48"),
            f"{'А' * POSITION_TITLE_INPUT_MAX_LENGTH} 48",
        )

    def test_rejects_position_title_when_appended_size_exceeds_prom_limit(self):
        with self.assertRaises(PositionTitleValidationError):
            position_title_for_size("А" * 108, "48")

    def test_accepts_ukrainian_position_title_when_appended_size_fits_prom_limit(self):
        self.assertEqual(
            position_title_ukr_for_size("А" * POSITION_TITLE_UKR_INPUT_MAX_LENGTH, "48"),
            f"{'А' * POSITION_TITLE_UKR_INPUT_MAX_LENGTH} 48",
        )

    def test_rejects_ukrainian_position_title_when_appended_size_exceeds_prom_limit(self):
        with self.assertRaises(PositionTitleValidationError):
            position_title_ukr_for_size("А" * 128, "48")


if __name__ == "__main__":
    unittest.main()
