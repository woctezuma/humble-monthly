"""Generate interactive Plotly visualizations from Humble Monthly bundle data.

This module creates interactive HTML plots that allow exploring trends in
bundle content over time, complementing the static matplotlib plots.
"""

import logging
import pathlib

import numpy as np

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from fill_in_meta_data import build_dictionary_with_metadata
from plot_time_series import prepare_all_data_for_display

logger = logging.getLogger(__name__)


def create_interactive_time_series_plot(
    x_tick_as_dates,
    x_list,
    feature_str,
    output_folder='interactive_plots/',
):
    """Create an interactive Plotly plot with confidence intervals.

    Args:
        x_tick_as_dates: X-axis values (dates).
        x_list: List of lists of values per time point.
        feature_str: Name of the feature.
        output_folder: Where to save the HTML file.

    Returns:
        Path to the saved HTML file, or None if Plotly is unavailable.
    """
    if not PLOTLY_AVAILABLE:
        logger.warning('Plotly is not installed. Skipping interactive plot.')
        return None

    x_vec = [np.array(xi) for xi in x_list]
    mean = np.array([np.mean(xi) for xi in x_vec])

    try:
        sig = np.array([np.std(xi) / np.sqrt(len(xi)) for xi in x_vec])
        confidence_factor = 1.96
        ub = mean + confidence_factor * sig
        lb = mean - confidence_factor * sig
    except (TypeError, ValueError):
        sig = None
        ub = None
        lb = None

    fig = go.Figure()

    if ub is not None and lb is not None:
        # Confidence interval shading
        fig.add_trace(
            go.Scatter(
                x=list(x_tick_as_dates) + list(x_tick_as_dates)[::-1],
                y=list(ub) + list(lb)[::-1],
                fill='toself',
                fillcolor='rgba(0, 100, 255, 0.2)',
                line=dict(color='rgba(255,255,255,0)'),
                name='95% Confidence Interval',
                hoverinfo='skip',
            )
        )

    fig.add_trace(
        go.Scatter(
            x=list(x_tick_as_dates),
            y=list(mean),
            mode='lines+markers',
            name='Mean',
            line=dict(color='rgb(0, 100, 255)', dash='dash'),
        )
    )

    fig.update_layout(
        title=feature_str + (', with 95% confidence' if ub is not None else ''),
        xaxis_title='Bundle Release Date',
        yaxis_title=feature_str,
        hovermode='x unified',
        template='plotly_white',
        width=900,
        height=500,
    )

    pathlib.Path(output_folder).mkdir(parents=True, exist_ok=True)
    formatted_filename = (
        feature_str.lower().replace(' ', '_').replace('(', '_').replace(')', '_')
    )
    output_path = f'{output_folder}{formatted_filename}.html'
    fig.write_html(output_path)
    logger.info(f'Saved interactive plot to {output_path}')

    return output_path


def generate_all_interactive_plots(bundles, output_folder='interactive_plots/'):
    """Generate all interactive plots from bundle data.

    Args:
        bundles: Enriched bundle dictionary.
        output_folder: Directory to save HTML files.

    Returns:
        List of paths to generated HTML files.
    """
    if not PLOTLY_AVAILABLE:
        logger.warning(
            'Plotly is not installed. Install it with: pip install plotly'
        )
        return []

    (
        time_series_bundle_release_date,
        time_series_bundle_content_release_dates,
        time_series_bundle_content_app_ids,
    ) = prepare_all_data_for_display(bundles)

    x_tick_as_dates = time_series_bundle_release_date
    generated_files = []

    # Number of games per bundle
    generated_files.append(
        create_interactive_time_series_plot(
            x_tick_as_dates,
            [len(bundle) for bundle in time_series_bundle_content_app_ids],
            'Number of Steam games',
            output_folder,
        )
    )

    # Time to bundle (in years)
    x_list = [
        [(bundle_date - game_date).days / 365.25 for game_date in content_dates]
        for (bundle_date, content_dates) in zip(
            time_series_bundle_release_date,
            time_series_bundle_content_release_dates,
        )
    ]
    generated_files.append(
        create_interactive_time_series_plot(
            x_tick_as_dates,
            x_list,
            'Time to bundle (in years)',
            output_folder,
        )
    )

    return [f for f in generated_files if f is not None]


def main():
    """Main entry point: build data and generate interactive plots."""
    logging.basicConfig(level=logging.INFO)

    if not PLOTLY_AVAILABLE:
        print('Plotly is not installed. Install it with: pip install plotly')
        return False

    filename = 'data/wiki_humble_monthly.txt'
    humble_bundles = build_dictionary_with_metadata(filename)

    files = generate_all_interactive_plots(humble_bundles)
    print(f'Generated {len(files)} interactive plots.')
    return True


if __name__ == '__main__':
    main()
