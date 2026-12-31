# Public Indian market-data sources

This is a research register, not a statement that every dataset is licensed for unrestricted reuse.

## 1. NIFTY 50 intraday index candles

- Project: [technovusin/nifty50-historical-data](https://github.com/technovusin/nifty50-historical-data)
- README describes 1-minute NIFTY 50 candles from 3 April 2017 and 15-second candles from 4 September 2026.
- The README documents IST timestamps, OHLC columns, and says volume exists only in 2026 one-minute files. It describes that index volume as the aggregate traded volume of constituent stocks.
- Suitable for: index price structure, TPO/AMT experiments, candle research and historical replay after validation.
- Not suitable for: futures/options traded volume, true footprint, bid/ask delta, or institutional identity.
- **Licence status: not yet verified.** Do not redistribute or bundle until the repository's LICENSE is checked and the data provenance is understood.

## 2. NSE official derivatives reports

- Official portal: [NSE All Reports – Derivatives](https://www.nseindia.com/all-reports-derivatives)
- The portal lists daily F&O UDiFF bhavcopy ZIPs, daily settlement prices, volatility, participant-wise open interest, participant-wise trading volumes, FII derivatives statistics and related reports.
- Suitable for: end-of-day futures/options contract statistics, OI changes, participant-category context and options research.
- Not suitable for: intraday trade-by-trade order flow or real-time HFT detection.
- Historical contract-wise price/volume archives are also exposed through the portal's archive interface.
- **Access and reuse:** availability on a public page does not automatically grant redistribution rights. Review NSE's current terms and applicable data-use conditions before automated collection or redistribution.

## 3. NSE F&O archive mirror / downloader project

- Project: [SantoshSrinivas79/NSE-FNO-Data-bank](https://github.com/SantoshSrinivas79/NSE-FNO-Data-bank)
- Its README documents the NSE format change: legacy daily F&O bhavcopy ZIPs through 5 July 2024 and UDiFF ZIPs from 8 July 2024.
- Treat this as a convenience/reference project; prefer the official NSE report as the source of record and validate every downloaded file.

## Data onboarding policy

Before adding a dataset to `sample_data/` or using it in backtests:

1. Record source URL, retrieval date, coverage, timezone, symbol universe and field definitions.
2. Inspect the actual file header and sample rows; verify OHLC invariants, duplicates, gaps and volume semantics.
3. Check the dataset's explicit licence and source terms.
4. Preserve the original file or a checksum so transformations are reproducible.
5. Label data quality honestly: verified, estimated, simulated or unknown.

Public historical data is useful for developing and testing calculations. It does not replace a licensed live feed, and synthetic data is not evidence of predictive performance.
