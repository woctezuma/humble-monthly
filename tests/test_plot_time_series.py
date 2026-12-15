"""Unit tests for plot_time_series.py module."""

import datetime
import unittest

import numpy as np

from plot_time_series import (
    build_time_series_of_bundle_content_app_ids,
    build_time_series_of_bundle_content_release_dates,
    build_time_series_of_bundle_release_date,
    plot_time_series,
    prepare_all_data_for_display,
)


class TestPlotTimeSeries(unittest.TestCase):
    """Tests for time series building and plotting functions."""

    def setUp(self):
        """Create sample bundle data for testing."""
        self.sample_bundles = {
            '2015-11': {
                'bundle-name': 'November 2015 Humble Monthly Bundle',
                'release-date': datetime.datetime(2015, 11, 6),
                'content': {
                    '271590': {
                        'game-name': 'Saints Row IV',
                        'release-date': datetime.datetime(2013, 8, 20),
                    },
                    '346010': {
                        'game-name': 'Besiege',
                        'release-date': datetime.datetime(2015, 1, 29),
                    },
                },
            },
            '2015-12': {
                'bundle-name': 'December 2015 Humble Monthly Bundle',
                'release-date': datetime.datetime(2015, 12, 4),
                'content': {
                    '376520': {
                        'game-name': 'Banished',
                        'release-date': datetime.datetime(2014, 2, 21),
                    },
                },
            },
        }

    def test_build_time_series_of_bundle_release_date(self):
        """Test building release date time series."""
        result = build_time_series_of_bundle_release_date(self.sample_bundles)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], datetime.datetime(2015, 11, 6))
        self.assertEqual(result[1], datetime.datetime(2015, 12, 4))

    def test_build_time_series_of_bundle_content_release_dates(self):
        """Test building content release dates time series."""
        result = build_time_series_of_bundle_content_release_dates(self.sample_bundles)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(result[0]), 2)  # Two games in first bundle
        self.assertEqual(len(result[1]), 1)  # One game in second bundle

    def test_build_time_series_of_bundle_content_app_ids(self):
        """Test building app IDs time series."""
        result = build_time_series_of_bundle_content_app_ids(self.sample_bundles)
        self.assertEqual(len(result), 2)
        self.assertIn('271590', result[0])
        self.assertIn('346010', result[0])
        self.assertIn('376520', result[1])

    def test_prepare_all_data_for_display(self):
        """Test preparing all data for display."""
        (
            release_dates,
            content_dates,
            app_ids,
        ) = prepare_all_data_for_display(self.sample_bundles)

        self.assertEqual(len(release_dates), 2)
        self.assertEqual(len(content_dates), 2)
        self.assertEqual(len(app_ids), 2)

    def test_prepare_all_data_verbose(self):
        """Test verbose mode doesn't raise errors."""
        result = prepare_all_data_for_display(self.sample_bundles, verbose=True)
        self.assertIsNotNone(result)

    def test_plot_time_series_save_to_file(self):
        """Test plotting and saving to file."""
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            x_list = [[1, 2, 3], [4, 5, 6]]
            plot_time_series(
                x_list,
                'Test Feature',
                x_tick_as_dates=[0, 1],
                output_folder=tmpdir + '/',
            )
            # Check that a file was created
            files = os.listdir(tmpdir)
            self.assertTrue(len(files) > 0)
            self.assertTrue(any(f.endswith('.png') for f in files))

    def test_plot_time_series_no_confidence_interval(self):
        """Test plotting with single values (no CI)."""
        x_list = [[5], [10]]
        # Should not raise even without confidence interval
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            plot_time_series(
                x_list,
                'Single Values',
                x_tick_as_dates=[0, 1],
                output_folder=tmpdir + '/',
            )


if __name__ == '__main__':
    unittest.main()
