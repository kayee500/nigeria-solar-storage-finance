#!/usr/bin/env bash
# Reproduce all results and figures. Run from the repository root.
set -e
python3 src/prepare_data.py          # clean CBN, NBS and NASA inputs into data/processed
python3 src/run_case.py              # Lagos small shop, detailed output
python3 src/cases.py                 # nine cases, base results
python3 src/sizing_and_grid.py       # clinic sizing and grid-hours tests
python3 src/sensitivity.py           # Lagos shop sensitivity tests
python3 src/sensitivity_nine.py      # robustness tests, nine cases
python3 src/local_prices.py          # local installed prices, Kano and Port Harcourt
python3 src/appliance_cases.py        # appliance-based load profiles
python3 src/grid_curve.py            # value and risk against grid hours, Lagos
python3 src/emissions.py             # emissions avoided
python3 src/survey_shop.py           # survey-based small shop
if [ -f data/raw/peoplesun/peoplesun_ent_anon.csv ]; then python3 src/peoplesun.py; fi
if [ -f data/raw/es_microdata/Nigeria-2025-full-data.dta ]; then python3 src/enterprise_survey.py; fi
python3 src/calibrated_grid.py       # nine cases with survey-based grid hours
python3 src/figures.py               # figures 1 to 4
