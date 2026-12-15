# noinspection PyPep8Naming
"""Match Humble Monthly bundle games to Steam app IDs and fetch metadata.

This module reads the parsed wiki data, matches game names to Steam app IDs
using SteamSpy (with Levenshtein distance), fixes known mismatches using a
JSON config file, and enriches the data with release dates from the Steam API.
"""

import datetime
import json
import logging
import pathlib

import Levenshtein as lv
import steampi.calendar
import steampi.text_distances
import steamspypi

from api_utils import retry_on_failure, safe_api_call
from parse_wiki import build_dictionary

logger = logging.getLogger(__name__)


def load_hardcoded_matches(config_path=None):
    """Load hardcoded game name matches from a JSON config file.

    Args:
        config_path: Path to the JSON config file. Defaults to
            ``config/hardcoded_matches.json`` relative to this module.

    Returns:
        A dict with keys ``correct_matches`` and ``incorrect_match_fixes``.
    """
    if config_path is None:
        config_path = (
            pathlib.Path(__file__).parent / 'config' / 'hardcoded_matches.json'
        )

    with open(config_path, encoding='utf-8') as f:
        return json.load(f)


def list_all_games(bundles):
    """Collect all unique game names across all bundles.

    Args:
        bundles: Dictionary mapping bundle names to lists of game names.

    Returns:
        A set of unique game names.
    """
    game_names = set()
    for bundle_content in bundles.values():
        for game_name in bundle_content:
            game_names.add(game_name)

    return game_names


def match_game_name_with_app_id(
    game_name_input,
    steamspy_database,
    num_closest_neighbors=1,
):
    """Find the closest Steam app ID(s) for a given game name.

    Args:
        game_name_input: The game name to match.
        steamspy_database: The SteamSpy database dictionary.
        num_closest_neighbors: Number of closest matches to return.

    Returns:
        Tuple of (app_ids, distances, matched_names).
    """
    (sorted_app_ids, dist) = steampi.text_distances.find_most_similar_game_names(
        game_name_input,
        steamspy_database,
    )

    closest_app_id = sorted_app_ids[0:num_closest_neighbors]
    closest_distance = [dist[appID] for appID in closest_app_id]
    closest_name = [steamspy_database[appID]['name'] for appID in closest_app_id]

    return closest_app_id, closest_distance, closest_name


@retry_on_failure(max_retries=3, delay=3, backoff=2, exceptions=(Exception,))
def _load_steamspy_database():
    """Load the SteamSpy database with retry logic."""
    return steamspypi.load()


def match_all_game_names_with_app_id(game_names, num_closest_neighbors=1):
    """Match all game names to Steam app IDs using SteamSpy.

    Args:
        game_names: Iterable of game names to match.
        num_closest_neighbors: Number of closest matches per game.

    Returns:
        Dictionary mapping each game name to its match metadata.
    """
    steamspy_database = _load_steamspy_database()

    matched_meta_data_dict = {}

    for game_name in game_names:
        (closest_app_id, closest_distance, closest_name) = match_game_name_with_app_id(
            game_name,
            steamspy_database,
            num_closest_neighbors,
        )

        matched_meta_data_dict[game_name] = {
            'original-name': game_name,
            'matched-name': closest_name,
            'appID': closest_app_id,
            'Levenshtein-distance': closest_distance,
        }

    return matched_meta_data_dict


def adjust_date_to_first_friday_of_the_month(release_date_as_datetime):
    """Adjust a date to the first Friday of its month.

    Humble Monthly bundles are released on the first Friday of each month.

    Args:
        release_date_as_datetime: A datetime object.

    Returns:
        The datetime adjusted to the first Friday of the month.
    """
    weekday_int = release_date_as_datetime.isoweekday()
    friday_int = 5  # Monday=1, ..., Friday=5, ..., Sunday=7

    if weekday_int <= friday_int:
        delta_to_next_friday = friday_int - weekday_int
    else:
        num_days_in_a_week = 7
        delta_to_next_friday = num_days_in_a_week + friday_int - weekday_int

    return release_date_as_datetime + datetime.timedelta(days=delta_to_next_friday)


def get_bundle_release_date(bundle_name):
    """Extract the release date (first Friday of the month) from a bundle name.

    Args:
        bundle_name: e.g. 'November 2015 Humble Monthly Bundle'.

    Returns:
        A datetime representing the first Friday of that month.
    """
    release_date_str = bundle_name.rsplit('Humble Monthly Bundle')[0].strip()
    release_date_as_datetime = datetime.datetime.strptime(release_date_str, '%B %Y')
    return adjust_date_to_first_friday_of_the_month(release_date_as_datetime)


@retry_on_failure(max_retries=3, delay=2, backoff=2, exceptions=(Exception,))
def _fetch_release_date_as_datetime(app_id):
    """Fetch a game's release date from the Steam API with retry logic."""
    return steampi.calendar.get_release_date_as_datetime(app_id)


def get_game_release_date_with_app_id(app_id, is_verbose=False):
    """Get the release date for a Steam app ID, with error handling.

    Args:
        app_id: The Steam app ID.
        is_verbose: If True, log warnings for missing data.

    Returns:
        A datetime object, or None if the release date could not be found.
    """
    try:
        return _fetch_release_date_as_datetime(app_id)
    except ValueError:
        if is_verbose:
            release_date = safe_api_call(
                steampi.calendar.get_release_date_as_str, app_id, default='unknown'
            )
            logger.warning(
                f'No release date ({release_date}) found for app_id={app_id}'
            )
        return None
    except Exception as e:
        logger.error(f'Failed to fetch release date for app_id={app_id}: {e}')
        return None


def get_game_release_date(game_name, matched_meta_data_dict, is_verbose=False):
    """Get the release date for a game, trying multiple app ID matches.

    Args:
        game_name: The game name.
        matched_meta_data_dict: Dictionary of matched metadata.
        is_verbose: If True, print diagnostic information.

    Returns:
        Tuple of (release_date, number_of_attempts).
    """
    try:
        meta_data = matched_meta_data_dict[game_name]['appID']
    except KeyError:
        meta_data = []

    release_date = None
    app_id_try_count = 0

    while (release_date is None) and (app_id_try_count < len(meta_data)):
        app_id = meta_data[app_id_try_count]
        release_date = get_game_release_date_with_app_id(app_id, is_verbose)
        app_id_try_count += 1

    if (app_id_try_count > 1) and is_verbose:
        logger.info(f'Release date found with match#{app_id_try_count}')

    if (release_date is None) and is_verbose:
        logger.warning(f'No release date found for {game_name}')

    return release_date, app_id_try_count


def check_if_incorrect_match(game_name, matched_meta_data_dict):
    """Return True if the game name match is likely incorrect.

    A match is considered correct if either the Levenshtein distance is zero,
    or the game name is among the manually verified correct matches (loaded
    from the JSON config file).
    """
    has_zero_levenshtein_distance = bool(
        matched_meta_data_dict[game_name]['Levenshtein-distance'][0] == 0,
    )

    hardcoded = load_hardcoded_matches()
    correct_matches = hardcoded.get('correct_matches', {})

    is_manually_detected_correct_match = bool(game_name in correct_matches)

    is_correct_match = (
        has_zero_levenshtein_distance or is_manually_detected_correct_match
    )

    return not is_correct_match


def fix_incorrect_match(game_name):
    """Return the fixed appID for a known incorrect match, or None.

    Args:
        game_name: The game name to look up in the fixes config.

    Returns:
        The corrected Steam appID as a string, or None if not found.
    """
    hardcoded = load_hardcoded_matches()
    fixes = hardcoded.get('incorrect_match_fixes', {})

    return fixes.get(game_name)


def fix_matched_meta_data_dict(matched_meta_data_dict, is_verbose=False):
    """Fix or remove incorrect game name matches.

    Args:
        matched_meta_data_dict: Dictionary of matched metadata to fix.
        is_verbose: If True, log details about fixes and deletions.

    Returns:
        The corrected dictionary.
    """
    steamspy_database = _load_steamspy_database()

    all_game_names = list(matched_meta_data_dict.keys())

    for game_name in all_game_names:
        if check_if_incorrect_match(game_name, matched_meta_data_dict):
            fixed_app_id = fix_incorrect_match(game_name)
            if fixed_app_id is not None:
                fixed_matched_name = steamspy_database[fixed_app_id]['name']
                fixed_distance = lv.distance(
                    game_name.lower(),
                    fixed_matched_name.lower(),
                )

                matched_meta_data_dict[game_name]['matched-name'] = [fixed_matched_name]
                matched_meta_data_dict[game_name]['appID'] = [fixed_app_id]
                matched_meta_data_dict[game_name]['Levenshtein-distance'] = [
                    fixed_distance,
                ]
            else:
                if is_verbose:
                    logger.info(f'Deleting unfixable entry for {game_name}')
                del matched_meta_data_dict[game_name]

    return matched_meta_data_dict


def display_matches(game_names, matched_meta_data_dict):
    """Display all game name matches for manual verification.

    Args:
        game_names: Iterable of game names.
        matched_meta_data_dict: Dictionary of matched metadata.
    """
    for game_name in sorted(game_names):
        try:
            distance = matched_meta_data_dict[game_name]['Levenshtein-distance'][0]
            matched_name = matched_meta_data_dict[game_name]['matched-name'][0]
            status = '>0' if distance > 0 else '=='
            print(f"{status}\t'{game_name}'\t:\t'{matched_name}',")
        except KeyError:
            print(f"!=\t'{game_name}'\t:\t'',")


def filter_dictionary_with_meta_data(
    bundles_raw_dict,
    matched_meta_data_dict,
    is_verbose=False,
):
    """Filter bundles to include only games with known release dates.

    Args:
        bundles_raw_dict: Raw bundle dictionary from parse_wiki.
        matched_meta_data_dict: Dictionary of matched metadata.
        is_verbose: If True, log diagnostic information.

    Returns:
        Enriched dictionary keyed by 'YYYY-MM' with release dates and content.
    """
    bundles_with_meta_data_dict = {}

    for bundle_name in bundles_raw_dict:
        release_date = get_bundle_release_date(bundle_name)

        if release_date is not None:
            monthly_bundle_id = datetime.datetime.strftime(release_date, '%Y-%m')

            bundles_with_meta_data_dict[monthly_bundle_id] = {
                'bundle-name': bundle_name,
                'release-date': release_date,
                'content': {},
            }

            for game_name in bundles_raw_dict[bundle_name]:
                (game_release_date, _) = get_game_release_date(
                    game_name,
                    matched_meta_data_dict,
                    is_verbose,
                )

                if game_release_date is not None:
                    matched_name = matched_meta_data_dict[game_name]['matched-name'][0]
                    app_id = matched_meta_data_dict[game_name]['appID'][0]

                    bundles_with_meta_data_dict[monthly_bundle_id]['content'][app_id] = {
                        'game-name': matched_name,
                        'release-date': game_release_date,
                    }

    return bundles_with_meta_data_dict


def build_dictionary_with_metadata(fname, is_verbose=False):
    """Build a fully enriched dictionary of Humble Monthly bundles.

    Args:
        fname: Path to the wiki text file.
        is_verbose: If True, display matches and diagnostics.

    Returns:
        Dictionary keyed by 'YYYY-MM' with full bundle metadata.
    """
    bundles = build_dictionary(fname)
    game_names = list_all_games(bundles)

    num_closest_neighbors = 1
    matched_meta_data_dict = match_all_game_names_with_app_id(
        game_names,
        num_closest_neighbors,
    )

    matched_meta_data_dict = fix_matched_meta_data_dict(
        matched_meta_data_dict,
        is_verbose,
    )

    if is_verbose:
        display_matches(game_names, matched_meta_data_dict)

    return filter_dictionary_with_meta_data(
        bundles,
        matched_meta_data_dict,
        is_verbose,
    )


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    filename = 'data/wiki_humble_monthly.txt'
    verbose = True
    humble_bundles = build_dictionary_with_metadata(filename, verbose)
    print(humble_bundles)
