"""Unit tests for fill_in_meta_data.py module."""

import datetime
import unittest
from unittest.mock import MagicMock, patch

from fill_in_meta_data import (
    adjust_date_to_first_friday_of_the_month,
    check_if_incorrect_match,
    filter_dictionary_with_meta_data,
    fix_incorrect_match,
    get_bundle_release_date,
    list_all_games,
)


class TestFillInMetaData(unittest.TestCase):
    """Tests for metadata functions."""

    def test_list_all_games(self):
        """Test collecting all unique game names from bundles."""
        bundles = {
            'Bundle1': ['GameA', 'GameB'],
            'Bundle2': ['GameB', 'GameC'],
        }
        result = list_all_games(bundles)
        self.assertEqual(result, {'GameA', 'GameB', 'GameC'})

    def test_list_all_games_empty(self):
        """Test with empty bundles dictionary."""
        result = list_all_games({})
        self.assertEqual(result, set())

    def test_adjust_date_to_first_friday_monday(self):
        """Test adjustment from a Monday to the first Friday."""
        # November 2, 2015 is a Monday
        date = datetime.datetime(2015, 11, 2)
        result = adjust_date_to_first_friday_of_the_month(date)
        # First Friday of November 2015 is November 6
        self.assertEqual(result, datetime.datetime(2015, 11, 6))

    def test_adjust_date_to_first_friday_friday(self):
        """Test when the date is already a Friday."""
        # November 6, 2015 is a Friday
        date = datetime.datetime(2015, 11, 6)
        result = adjust_date_to_first_friday_of_the_month(date)
        self.assertEqual(result, datetime.datetime(2015, 11, 6))

    def test_adjust_date_to_first_friday_saturday(self):
        """Test adjustment from a Saturday to the next Friday."""
        # November 7, 2015 is a Saturday
        date = datetime.datetime(2015, 11, 7)
        result = adjust_date_to_first_friday_of_the_month(date)
        # Next Friday is November 13
        self.assertEqual(result, datetime.datetime(2015, 11, 13))

    def test_get_bundle_release_date(self):
        """Test extracting release date from bundle name."""
        bundle_name = 'November 2015 Humble Monthly Bundle'
        result = get_bundle_release_date(bundle_name)
        self.assertIsInstance(result, datetime.datetime)
        # First Friday of November 2015
        self.assertEqual(result, datetime.datetime(2015, 11, 6))

    def test_get_bundle_release_date_december(self):
        """Test with December bundle."""
        bundle_name = 'December 2015 Humble Monthly Bundle'
        result = get_bundle_release_date(bundle_name)
        # First Friday of December 2015 is December 4
        self.assertEqual(result, datetime.datetime(2015, 12, 4))

    def test_check_if_incorrect_match_zero_distance(self):
        """Test that zero Levenshtein distance is not incorrect."""
        matched_meta_data_dict = {
            'GameA': {'Levenshtein-distance': [0]},
        }
        result = check_if_incorrect_match('GameA', matched_meta_data_dict)
        self.assertFalse(result)

    def test_check_if_incorrect_match_positive_distance(self):
        """Test that positive distance without hardcoded match is incorrect."""
        matched_meta_data_dict = {
            'UnknownGame': {'Levenshtein-distance': [5]},
        }
        result = check_if_incorrect_match('UnknownGame', matched_meta_data_dict)
        self.assertTrue(result)

    def test_check_if_incorrect_match_hardcoded(self):
        """Test that hardcoded correct matches are not incorrect."""
        matched_meta_data_dict = {
            'ABZÛ': {'Levenshtein-distance': [2]},
        }
        result = check_if_incorrect_match('ABZÛ', matched_meta_data_dict)
        self.assertFalse(result)

    def test_fix_incorrect_match_known(self):
        """Test fixing a known incorrect match."""
        result = fix_incorrect_match('Brigador')
        self.assertEqual(result, '274500')

    def test_fix_incorrect_match_unknown(self):
        """Test that unknown game returns None."""
        result = fix_incorrect_match('UnknownGame')
        self.assertIsNone(result)

    def test_filter_dictionary_with_meta_data(self):
        """Test filtering bundles with metadata."""
        bundles_raw_dict = {
            'November 2015 Humble Monthly Bundle': ['Saints Row IV', 'Besiege'],
        }
        matched_meta_data_dict = {
            'Saints Row IV': {
                'appID': ['271590'],
                'matched-name': ['Saints Row IV'],
            },
            'Besiege': {
                'appID': ['346010'],
                'matched-name': ['Besiege'],
            },
        }

        with patch('fill_in_meta_data.get_game_release_date') as mock_release_date:
            mock_release_date.return_value = (datetime.datetime(2013, 8, 20), 1)
            result = filter_dictionary_with_meta_data(
                bundles_raw_dict, matched_meta_data_dict
            )

        self.assertIn('2015-11', result)
        self.assertIn('content', result['2015-11'])


if __name__ == '__main__':
    unittest.main()
