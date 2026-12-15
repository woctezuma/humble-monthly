# Architecture

## Project Structure

```
humble-monthly/
├── data/                    # Data files
│   ├── wiki_humble_monthly.txt   # Bundle data from Wikipedia
│   ├── appdetails/               # Steam API app details (JSON)
│   └── README.md
├── tests/                   # Unit tests
│   ├── test_parse_wiki.py
│   ├── test_fill_in_meta_data.py
│   └── test_plot_time_series.py
├── docs/                    # Documentation
│   ├── PLOTS.md
│   └── ARCHITECTURE.md
├── parse_wiki.py            # Parse Wikipedia bundle data
├── fill_in_meta_data.py     # Match games to Steam IDs, fetch metadata
├── plot_time_series.py      # Generate time series plots
├── api_utils.py             # Retry logic for external API calls
├── config/                  # Configuration files
│   └── hardcoded_matches.json
├── requirements.txt
└── README.md
```

## Data Flow

1. **`parse_wiki.py`** reads `data/wiki_humble_monthly.txt` and builds a dictionary of bundles → games
2. **`fill_in_meta_data.py`** matches game names to Steam app IDs using SteamSpy, fetches release dates, and filters out games without Steam keys
3. **`plot_time_series.py`** generates matplotlib plots from the enriched data
4. **`interactive_plots.py`** generates interactive Plotly visualizations

## External Dependencies

- **SteamSpy API** (`steamspypi`): Game metadata, reviews, owners
- **Steam API** (`steampi`): Release dates, app details
- **Wikipedia**: Source data for bundle contents

All external API calls use retry logic with exponential backoff (see `api_utils.py`).
