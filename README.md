# GEFS Forecast Verification Toolkit

Score ensemble temperature forecasts by lead time using two small CSV files.
This offline Python tool works with GEFS forecasts already extracted to sites
and other equally weighted ensembles. It does not download data or read GRIB files.

## Try it

Run from the repository root with Python 3.10 or later. No dependencies or API keys.

```sh
python verify.py examples/forecasts.csv examples/observations.csv --members 2
python -m unittest -v
```

The synthetic example produces JSON with these results. All scores are in °C.

| Lead (h) | Matched | Missing observations | Bias | MAE | RMSE | CRPS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 | 2 | 0 | 0 | 1 | 1 | 0.5 |
| 48 | 1 | 1 | 0 | 0 | 0 | 0.5 |

At 24 hours the two errors cancel in the bias. At 48 hours the ensemble mean
matches the observation, but the members sit one degree either side of it.
The continuous ranked probability score (CRPS) captures that spread.

## Use your own data

- [Forecasts](examples/forecasts.csv) contain one row per site, initialization time, nonnegative integer lead in hours and unique member ID.
- [Observations](examples/observations.csv) contain one row per site and valid time.
- Use matching site identifiers, instantaneous temperatures in Celsius and ISO 8601 times with Z or an explicit UTC offset. Match the physical variable and site elevation before scoring.
- Pass `--members N` to enforce a member count for each available case. By default all available members are used. Check member identities and missing forecast cycles upstream.

A case matches an observation at the same site and exact time of initialization
plus lead. Each matched case has equal weight within a lead. Bias is the mean
of ensemble mean minus observation. MAE and RMSE use the same signed errors.
Empirical CRPS is the mean absolute distance to the observation minus half
the mean absolute difference over all ordered member pairs, including self-pairs.

Missing observations are counted and excluded. An entirely unmatched lead
has null scores. If no cases match at all, the command exits with an error.
Duplicates, malformed input fields and nonfinite temperatures also fail.
Different leads may cover different samples. Check coverage before comparing scores.

## Contributing

For a bug report, include a minimal synthetic CSV pair, your Python version,
and the result you expected. For a scoring change, include a test with a
hand-checkable example.

[MIT license](LICENSE)
