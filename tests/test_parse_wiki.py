"""Unit tests for parse_wiki.py module."""

import os
import tempfile
import unittest

from parse_wiki import build_dictionary, load_wiki_file, parse_bundle_name, parse_game_name


class TestParseWiki(unittest.TestCase):
    """Tests for the wiki parsing functions."""

    def setUp(self):
        """Create a temporary wiki file for testing."""
        self.test_content = """# Reference: https://en.wikipedia.org/wiki/List_of_Humble_Bundles

== Humble Monthly Bundles ==

{{BundleStart}}

{{BundleFirstRow|rowspan=3|Bundle='''November 2015 Humble Monthly Bundle'''|Period=October 2015|MTA=|title=''[[Saints Row IV]]''|Developer=[[Volition (company)|Volition]]|Year=2013}}
{{Bundle|MTA=|title=''[[Besiege (video game)|Besiege]]''|Developer=Spiderling Studios|Release=2015}}
{{Bundle|MTA=|title=''[[Valkyria Chronicles]]''|Developer=[[Sega]]|Release=2014}}
{{BundleDescription|list={{collapsible list|title=Additional bundle details}}}}
{{BundleEnd}}
"""
        self.temp_file = tempfile.NamedTemporaryFile(
            mode='w', suffix='.txt', delete=False, encoding='utf8'
        )
        self.temp_file.write(self.test_content)
        self.temp_file.close()
        self.temp_path = self.temp_file.name

    def tearDown(self):
        """Clean up temporary file."""
        os.unlink(self.temp_path)

    def test_load_wiki_file(self):
        """Test that load_wiki_file returns stripped lines."""
        lines = load_wiki_file(self.temp_path)
        self.assertIsInstance(lines, list)
        self.assertTrue(len(lines) > 0)
        # All lines should be stripped
        for line in lines:
            self.assertEqual(line, line.strip())

    def test_parse_bundle_name(self):
        """Test extraction of bundle name from wiki markup."""
        wiki_str = "{{BundleFirstRow|rowspan=3|Bundle='''November 2015 Humble Monthly Bundle'''|Period=October 2015}}"
        result = parse_bundle_name(wiki_str)
        self.assertEqual(result, 'November 2015 Humble Monthly Bundle')

    def test_parse_bundle_name_with_refs(self):
        """Test bundle name extraction when refs are present."""
        wiki_str = "{{BundleFirstRow|rowspan=8|Bundle='''December 2015 Humble Monthly Bundle'''<ref name=\"epicbundle\" />|Period=November 2015}}"
        result = parse_bundle_name(wiki_str)
        self.assertEqual(result, 'December 2015 Humble Monthly Bundle')

    def test_parse_game_name_simple(self):
        """Test extraction of a simple game name."""
        wiki_str = "{{Bundle|MTA=|title=''[[Besiege (video game)|Besiege]]''|Developer=Spiderling Studios|Release=2015}}"
        result = parse_game_name(wiki_str)
        self.assertEqual(result, 'Besiege')

    def test_parse_game_name_with_hyperlink(self):
        """Test game name extraction with wiki hyperlink."""
        wiki_str = "{{Bundle|MTA=|title=''[[Saints Row IV]]''|Developer=[[Volition (company)|Volition]]|Year=2013}}"
        result = parse_game_name(wiki_str)
        self.assertEqual(result, 'Saints Row IV')

    def test_parse_game_name_with_colon(self):
        """Test game name with colon in title."""
        wiki_str = "{{Bundle|MTA=|title=''[[SanctuaryRPG]]: Black Edition''|Developer=[[Black Shell Games]]|Release=2015}}"
        result = parse_game_name(wiki_str)
        self.assertEqual(result, 'SanctuaryRPG: Black Edition')

    def test_parse_game_name_no_title(self):
        """Test that None is returned when no game title token is present."""
        wiki_str = "{{BundleDescription|list=Some description without game title}}"
        result = parse_game_name(wiki_str)
        self.assertIsNone(result)

    def test_parse_game_name_with_dlc(self):
        """Test game name with DLC notation."""
        wiki_str = "{{Bundle|MTA=|title=''[[Company of Heroes 2]]'' (+2 DLCs)|Developer=[[Relic Entertainment]]|Release=2014}}"
        result = parse_game_name(wiki_str)
        self.assertEqual(result, 'Company of Heroes 2 (+2 DLCs)')

    def test_build_dictionary(self):
        """Test building the full dictionary from wiki content."""
        bundles = build_dictionary(self.temp_path)
        self.assertIn('November 2015 Humble Monthly Bundle', bundles)
        games = bundles['November 2015 Humble Monthly Bundle']
        self.assertIn('Saints Row IV', games)
        self.assertIn('Besiege', games)
        self.assertIn('Valkyria Chronicles', games)
        self.assertEqual(len(games), 3)

    def test_build_dictionary_verbose(self):
        """Test build_dictionary with verbose mode (should not raise)."""
        bundles = build_dictionary(self.temp_path, is_verbose=True)
        self.assertIsInstance(bundles, dict)

    def test_empty_file(self):
        """Test handling of an empty wiki file."""
        empty_file = tempfile.NamedTemporaryFile(
            mode='w', suffix='.txt', delete=False, encoding='utf8'
        )
        empty_file.write("")
        empty_file.close()
        try:
            bundles = build_dictionary(empty_file.name)
            self.assertEqual(bundles, {})
        finally:
            os.unlink(empty_file.name)


if __name__ == '__main__':
    unittest.main()
