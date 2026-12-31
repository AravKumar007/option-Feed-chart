# Local Trading Workstation

A local-first Indian market analysis workstation. Development is happening on the `upgrade/data-foundation` branch; the existing application remains in place while the new foundation is built alongside it.

## Current milestone: historical data + Market Profile

- CSV ingestion for timestamp/date/epoch and OHLCV column variants.
- Validation of OHLC ranges, negative volume, missing required fields and empty files.
- Duplicate timestamp handling and chronological sorting.
- Market Profile: TPO counts, estimated volume-at-price, POC, VAH and VAL.
- Session summary: open/high/low/close, range and first-hour Initial Balance.
- Local FastAPI preview at `http://127.0.0.1:8075`.

### Windows 11 quick start

1. Install Python 3.11 or newer.
2. Double-click `run.bat`.
3. Open `http://127.0.0.1:8075` or `http://127.0.0.1:8075/docs`.

The starter sample is synthetic and exists only to verify the pipeline. It is not market history and must not be used to make trading decisions.

### Use your own CSV

Set `MARKET_DATA_CSV` to a local CSV path before starting the server. Required columns are timestamp (or datetime/date/epoch), open, high, low and close. Volume is optional and is never fabricated.

For a one-off validation and profile report:

```powershell
python -m core.data.cli path\to\your_data.csv --tick-size 0.05 --source "unknown"
```

Run the unit tests:

```powershell
python -m unittest discover -s tests -v
```

## Data integrity rules

- Missing volume remains `null`; it is not replaced with invented values.
- When OHLCV bars are used to distribute volume across touched price levels, the result is explicitly an **estimated volume profile**. It is not true trade-by-price volume.
- TPO counts are time-price observations, not traded volume.
- Ordinary OHLC bars cannot reconstruct bid/ask footprint, aggressor-side delta, queue position or HFT activity.
- Dataset provenance and quality must be recorded separately from the file format. Unknown sources remain labelled `unknown`.

## Public data research

See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for currently identified sources and limitations. No third-party historical dataset is bundled in this repository until its licence, provenance and schema have been checked.

## Existing application

The original dashboard, footprint and market-sentiment modules are retained. They currently include simulated feeds; those screens must continue to be labelled simulated until connected to a verified data source.
