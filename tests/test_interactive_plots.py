"""Unit tests for interactive_plots.py module."""

import pathlib
import tempfile
import unittest
from unittest.mock import patch

import interactive_plots


class TestInteractivePlots(unittest.TestCase):
    """Tests for interactive time series plotting."""

    def test_save_to_folder_without_trailing_slash(self):
        """Test saving HTML inside the requested output folder."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = interactive_plots.create_interactive_time_series_plot(
                [0, 1],
                [[1, 2, 3], [4, 5, 6]],
                'Test Feature',
                tmpdir,
            )

            expected_path = pathlib.Path(tmpdir) / 'test_feature.html'
            self.assertEqual(output_path, str(expected_path))
            self.assertTrue(expected_path.is_file())

    def test_scalar_values_match_single_item_samples(self):
        """Test that scalar values are handled like single-item samples."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('interactive_plots.go.Figure') as figure_class:
                interactive_plots.create_interactive_time_series_plot(
                    [0, 1],
                    [5, 10],
                    'Number of Steam games',
                    tmpdir,
                )

                self.assertEqual(
                    figure_class.return_value.add_trace.call_count,
                    2,
                )

    def test_empty_time_series(self):
        """Test that an empty time series is rejected clearly."""
        with self.assertRaisesRegex(ValueError, 'at least one time point'):
            interactive_plots.create_interactive_time_series_plot(
                [],
                [],
                'Test Feature',
            )

    def test_mismatched_time_series_lengths(self):
        """Test that X and Y values must have matching lengths."""
        with self.assertRaisesRegex(ValueError, 'same length'):
            interactive_plots.create_interactive_time_series_plot(
                [0, 1],
                [[1, 2, 3]],
                'Test Feature',
            )

    def test_empty_sample(self):
        """Test that every time point must contain a value."""
        with self.assertRaisesRegex(ValueError, 'at least one value'):
            interactive_plots.create_interactive_time_series_plot(
                [0],
                [[]],
                'Test Feature',
            )


if __name__ == '__main__':
    unittest.main()
