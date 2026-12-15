"""Generate time series plots from Humble Monthly bundle data.

This module builds time series from enriched bundle data and generates
matplotlib plots showing trends in game count, reviews, time-to-bundle,
and various SteamSpy metrics over time.
"""

import logging
import pathlib

import matplotlib
import steamspypi

from api_utils import retry_on_failure

matplotlib.use('Agg')

# noinspection PyPep8
import matplotlib.pyplot as plt

# noinspection PyPep8
import numpy as np

# noinspection PyPep8,PyPep8Naming
from matplotlib.colors import colorConverter as cc

# noinspection PyPep8
from fill_in_meta_data import build_dictionary_with_metadata

logger = logging.getLogger(__name__)


@retry_on_failure(max_retries=3, delay=3, backoff=2, exceptions=(Exception,))
def _load_steamspy_database():
    """Load the SteamSpy database with retry logic."""
    return steamspypi.load()


def build_time_series_of_bundle_release_date(bundles_dict):
    """Build a time series of bundle release dates.

    Args:
        bundles_dict: Enriched bundle dictionary keyed by 'YYYY-MM'.

    Returns:
        List of datetime objects, one per bundle, in chronological order.
    """
    months_in_chronological_order = sorted(bundles_dict.keys())
    return [
        bundles_dict[month]['release-date'] for month in months_in_chronological_order
    ]


def build_time_series_of_bundle_content_release_dates(bundles_dict):
    """Build a time series of game release dates for each bundle.

    Args:
        bundles_dict: Enriched bundle dictionary.

    Returns:
        List of lists of datetime objects (one list per bundle).
    """
    months_in_chronological_order = sorted(bundles_dict.keys())

    time_series = []
    for month in months_in_chronological_order:
        bundle_content = bundles_dict[month]['content']
        game_release_dates = [
            bundle_content[appID]['release-date'] for appID in bundle_content
        ]
        time_series.append(game_release_dates)

    return time_series


def build_time_series_of_bundle_content_app_ids(bundles_dict):
    """Build a time series of app IDs for each bundle.

    Args:
        bundles_dict: Enriched bundle dictionary.

    Returns:
        List of lists of app ID strings (one list per bundle).
    """
    months_in_chronological_order = sorted(bundles_dict.keys())

    time_series = []
    for month in months_in_chronological_order:
        app_ids = list(bundles_dict[month]['content'].keys())
        time_series.append(app_ids)

    return time_series


def plot_mean_and_ci(
    mean,
    lb,
    ub,
    x_tick_as_dates=None,
    color_mean=None,
    color_shading=None,
):
    """Plot a mean line with a shaded confidence interval.

    Reference: https://studywolf.wordpress.com/2017/11/21/matplotlib-legends-for-mean-and-confidence-interval-plots/
    """
    if x_tick_as_dates is None:
        x_tick_as_dates = range(mean.shape[0])

    plt.fill_between(x_tick_as_dates, ub, lb, color=color_shading, alpha=0.5)
    plt.plot(x_tick_as_dates, mean, color_mean)


def plot_time_series(
    x_list,
    feature_str,
    x_tick_as_dates=None,
    output_folder=None,
    color='b',
):
    """Plot a time series with optional 95% confidence interval.

    Args:
        x_list: List of lists of values (one list per time point).
        feature_str: Human-readable name of the feature being plotted.
        x_tick_as_dates: X-axis tick positions (e.g., dates).
        output_folder: If provided, save the plot as PNG; otherwise display.
        color: Base color for the plot.
    """
    x_vec = np.array([np.array(xi) for xi in x_list])

    mean = np.array([np.mean(xi) for xi in x_vec])
    try:
        sig = np.array([np.std(xi) / np.sqrt(len(xi)) for xi in x_vec])
        confidence_factor = 1.96
        ub = mean + confidence_factor * sig
        lb = mean - confidence_factor * sig
    except TypeError:
        sig = None
        ub = None
        lb = None

    fig, ax = plt.subplots(dpi=300)
    dotted_color = color + '--'

    if sig is not None:
        plot_mean_and_ci(
            mean,
            ub,
            lb,
            x_tick_as_dates,
            color_mean=dotted_color,
            color_shading=color,
        )
        plt.title(feature_str + ', with 95% confidence')
    else:
        plt.plot(x_tick_as_dates, mean, color)
        plt.title('Plot of ' + feature_str.lower())

    plt.ylabel(feature_str)
    plt.xlabel('Timeline since the first Humble Monthly bundle was released')

    import matplotlib.dates as mdates

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%b\\n%Y'))

    plt.tight_layout()
    plt.grid()

    if output_folder is not None:
        formatted_filename = (
            feature_str.lower().replace(' ', '_').replace('(', '_').replace(')', '_')
        )
        file_extension = '.png'

        pathlib.Path(output_folder).mkdir(parents=True, exist_ok=True)
        output_filename = output_folder + formatted_filename + file_extension

        fig.savefig(output_filename, bbox_inches='tight')
        plt.close(fig)
    else:
        plt.show()


def display_all_data(
    time_series_bundle_release_date,
    time_series_bundle_content_release_dates,
    time_series_bundle_content_app_ids,
    output_folder=None,
):
    """Generate all time series plots from prepared data.

    Args:
        time_series_bundle_release_date: List of bundle release dates.
        time_series_bundle_content_release_dates: Lists of game release dates per bundle.
        time_series_bundle_content_app_ids: Lists of app IDs per bundle.
        output_folder: If provided, save plots as PNG files.
    """
    steamspy_database = _load_steamspy_database()

    x_tick_as_dates = time_series_bundle_release_date

    # Number of Steam games per bundle
    plot_time_series(
        [len(bundle) for bundle in time_series_bundle_content_app_ids],
        'Number of Steam games',
        x_tick_as_dates,
        output_folder,
    )

    # Number of reviews
    x_list = [
        [
            (
                steamspy_database[appID]['positive']
                + steamspy_database[appID]['negative']
            )
            for appID in bundle_content
        ]
        for bundle_content in time_series_bundle_content_app_ids
    ]
    plot_time_series(x_list, 'Number of reviews', x_tick_as_dates, output_folder)

    # Time to bundle (in years)
    x_list = [
        [(bundle_date - game_date).days / 365.25 for game_date in content_dates]
        for (bundle_date, content_dates) in zip(
            time_series_bundle_release_date,
            time_series_bundle_content_release_dates,
        )
    ]
    plot_time_series(
        x_list, 'Time to bundle (in years)', x_tick_as_dates, output_folder
    )

    # Additional SteamSpy features
    feature_list = [
        'score_rank',
        'userscore',
        'positive',
        'negative',
        'owners',
        'players_forever',
        'average_forever',
        'median_forever',
        'price',
    ]

    for feature_str in feature_list:
        try:
            x_list = [
                [
                    int(steamspy_database[appID][feature_str])
                    for appID in bundle_content
                    if steamspy_database[appID][feature_str] != ''
                ]
                for bundle_content in time_series_bundle_content_app_ids
            ]
        except ValueError:
            logger.warning(f'Impossible conversion to int for feature = {feature_str}')
            continue
        except KeyError:
            logger.warning(f'Impossible to find feature = {feature_str}')
            continue

        plot_time_series(x_list, feature_str, x_tick_as_dates, output_folder)


def prepare_all_data_for_display(bundles, verbose=False):
    """Prepare time series data from enriched bundle dictionary.

    Args:
        bundles: Enriched bundle dictionary.
        verbose: If True, print intermediate results.

    Returns:
        Tuple of (release_dates, content_release_dates, app_ids).
    """
    time_series_bundle_release_date = build_time_series_of_bundle_release_date(bundles)
    if verbose:
        print(time_series_bundle_release_date)

    time_series_bundle_content_release_dates = (
        build_time_series_of_bundle_content_release_dates(bundles)
    )
    if verbose:
        print(time_series_bundle_content_release_dates)

    time_series_bundle_content_app_ids = build_time_series_of_bundle_content_app_ids(
        bundles,
    )
    if verbose:
        print(time_series_bundle_content_app_ids)

    return (
        time_series_bundle_release_date,
        time_series_bundle_content_release_dates,
        time_series_bundle_content_app_ids,
    )


def plot_all_time_series(
    bundles,
    save_to_file=False,
    verbose=False,
    remove_last_bundle_because_only_early_unlocks=False,
):
    """Generate all time series plots from bundle data.

    Args:
        bundles: Enriched bundle dictionary.
        save_to_file: If True, save plots to disk.
        verbose: If True, print intermediate data.
        remove_last_bundle_because_only_early_unlocks: If True, exclude the
            last bundle (typically only partially revealed).
    """
    (
        time_series_bundle_release_date,
        time_series_bundle_content_release_dates,
        time_series_bundle_content_app_ids,
    ) = prepare_all_data_for_display(bundles, verbose)

    if remove_last_bundle_because_only_early_unlocks:
        time_series_bundle_release_date = time_series_bundle_release_date[:-1]
        time_series_bundle_content_release_dates = (
            time_series_bundle_content_release_dates[:-1]
        )
        time_series_bundle_content_app_ids = time_series_bundle_content_app_ids[:-1]

    if save_to_file:
        output_folder = (
            'plots_fully_revealed_bundles/'
            if remove_last_bundle_because_only_early_unlocks
            else 'plots/'
        )
    else:
        output_folder = None

    display_all_data(
        time_series_bundle_release_date,
        time_series_bundle_content_release_dates,
        time_series_bundle_content_app_ids,
        output_folder,
    )


def main():
    """Main entry point: build data and generate all plots."""
    logging.basicConfig(level=logging.INFO)
    filename = 'data/wiki_humble_monthly.txt'
    humble_bundles = build_dictionary_with_metadata(filename)

    save_to_file = True
    is_verbose = True
    remove_last_bundle_because_only_early_unlocks = False

    plot_all_time_series(
        humble_bundles,
        save_to_file,
        is_verbose,
        remove_last_bundle_because_only_early_unlocks,
    )

    return True


if __name__ == '__main__':
    main()
