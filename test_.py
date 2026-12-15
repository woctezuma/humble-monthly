"""Main test suite entry point.

Run all tests with: python -m unittest discover -s tests -v
"""

import unittest

if __name__ == '__main__':
    # Discover and run all tests in the tests/ directory
    loader = unittest.TestLoader()
    suite = loader.discover('tests')
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    exit(0 if result.wasSuccessful() else 1)
