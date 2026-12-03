# Solar-plus-storage versus backup generators for Nigerian firms

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24801601.svg)](https://doi.org/10.5281/zenodo.24801601)

Code and data for the paper *Priced in dollars, paid in naira: Currency risk, the cost of capital and
solar-plus-storage for Nigerian firms after fuel subsidy removal* (John et al., manuscript submitted).

The model compares a firm that runs a petrol or diesel generator when the grid is off with the same
firm after it installs a solar-plus-storage package. It covers a small shop, a clinic and a
supermarket in Lagos, Kano and Port Harcourt, values the switch in nominal naira at a market-based
cost of equity, simulates 10,000 joint paths of the exchange rate and the dollar price of fuel, and
compares five financing routes (cash, naira loan, US dollar loan, and pay-to-own contracts with a
naira-fixed or dollar-linked fee).

## How to reproduce

```
pip install -r requirements.txt
./run_all.sh
```

Results are written to `results/` and figures to `figures/`. A full run takes a few minutes.

## Structure

| Path | Content |
|---|---|
| `src/prepare_data.py` | Cleans the CBN, NBS and NASA inputs into `data/processed/` |
| `src/model.py` | Hourly dispatch, cash flows, cost of capital, financing and Monte Carlo functions |
| `src/run_case.py` | Runs one firm in one city for all financing routes |
| `src/cases.py` | Definitions of the nine cases and base results |
| `src/sensitivity.py`, `src/sensitivity_nine.py` | Sensitivity and robustness tests |
| `src/sizing_and_grid.py`, `src/grid_curve.py` | System sizing and grid-quality tests |
| `src/local_prices.py` | Installed-price model and local prices for Kano and Port Harcourt |
| `src/appliance_profiles.py`, `src/appliance_cases.py` | Appliance-based load profiles and the nine cases run with them |
| `src/survey_shop.py` | Small shop calibrated to the PeopleSuN survey |
| `src/enterprise_survey.py`, `src/peoplesun.py`, `src/calibrated_grid.py` | Survey evidence on grid supply and survey-based grid hours |
| `src/emissions.py` | Emissions avoided |
| `src/figures.py` | Figures 1 to 4 |
| `data/raw/` | Source data (see below) |
| `data/processed/` | Cleaned inputs used by the model |
| `results/` | All results as CSV files |

## Data sources

| Data | Source | Included |
|---|---|---|
| Official exchange rate; Treasury bill and maximum lending rates | Central Bank of Nigeria | Yes |
| Monthly petrol and diesel prices by state, 2015 to 2026 | National Bureau of Statistics | Yes |
| Hourly irradiance and temperature, 2020 to 2025 | NASA POWER | Yes |
| Band B tariffs | NERC September 2026 supplementary orders (text extracts) | Text only |
| Equipment prices | Online listings and supplier price lists, November 2026 | Price log and installed-package prices (`data/raw/prices/`); screenshots and supplier invoices not included |
| Country risk premium | Damodaran, January 2026 | Parsed table only |
| Enterprise Survey, Nigeria 2025, firm-level file | World Bank Enterprise Surveys | **No** (licence does not allow redistribution; free on registration at enterprisesurveys.org; save as `data/raw/es_microdata/Nigeria-2025-full-data.dta`) |
| PeopleSuN enterprise survey, 2021 | Harvard Dataverse, doi:10.7910/DVN/GTNEJD | **No** (download and place in `data/raw/peoplesun/`) |

## How to cite the code

> John, K. S., Agboyi, O., & Biala, M. I. (2026). *Solar-plus-storage versus backup generators for Nigerian firms: code and processed
> results* [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24801601

Please also cite the manuscript if you use this code.

## Licence

Code: MIT licence. Data remain under the terms of their original publishers.
