# worldbank-metal-prices

Monthly Gold & Silver world commodity prices (USD/troy oz), 1960-01 to present,
extracted from the World Bank Commodity Price Data ("Pink Sheet" monthly release).

- Source: https://www.worldbank.org/en/research/commodity-markets
- Files: `data/gold.csv`, `data/silver.csv` - columns `date,usd_per_troy_oz`
- License: **CC BY 4.0** (see LICENSE) - inherited from the upstream dataset; this
  repo redistributes the extracted series unaltered
- Attribution: World Bank Commodity Price Data (Pink Sheet, monthly),
  © International Bank for Reconstruction and Development / The World Bank;
  extraction of the Gold/Silver columns to CSV counts as modification under CC BY
- Modifications: Gold & Silver columns only, values unaltered, converted to CSV
- Attribution / citation:
  "Source: The World Bank, Commodity Markets Pink Sheet (CC BY 4.0)"
- Note: prices are monthly reference averages (not intraday quotes); values end at
  the latest monthly release

## Update

    python3 fetch.py [--push]

The script scrapes the source page for the current release URL (the WB doc id
rotates with each release), extracts the Gold/Silver columns, rewrites the CSVs and
commits `data/` to the repo (needs `Xlsx` parsing only via Python stdlib). A weekly
GitHub Action runs the same script: `.github/workflows/fetch.yml`.
