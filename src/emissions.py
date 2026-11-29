"""Emissions avoided by switching from generator + grid to solar-plus-storage (+ backup generator).
Factors:
  CO2 from fuel: IPCC 2006 Guidelines, Vol. 2, Ch. 2-3 defaults (diesel 74,100 kg/TJ; motor gasoline 69,300 kg/TJ),
    net calorific values 43.0 (diesel) and 44.3 (gasoline) TJ/Gg, densities 0.84 and 0.745 kg/l.
  Local pollutants: US EPA AP-42 Table 3.3-1 (April 2025 file), uncontrolled industrial engines, lb/MMBtu fuel input,
    with higher heating values 45.6 MJ/kg (diesel) and 46.5 MJ/kg (gasoline).
  Grid: IFI harmonised default combined-margin factor for Nigeria, intermittent sources, 0.477 tCO2/MWh (v2.0, 2019).
  Valuation: US EPA (2023) social cost of carbon, 190 USD/tCO2 (2020 dollars, 2% near-term rate), shown for context only.
"""
import sys; sys.path.insert(0, 'src')
import pandas as pd, numpy as np
import cases, run_case as rc

DENS = {'diesel': 0.84, 'petrol': 0.745}
CO2_KG_L = {'diesel': 74100 * 43.0e-6 * 0.84, 'petrol': 69300 * 44.3e-6 * 0.745}   # kg CO2 per litre
HHV_MMBTU_L = {k: v * {'diesel': 45.6, 'petrol': 46.5}[k] / 1055.06 for k, v in DENS.items()}         # MMBtu per litre
LB_MMBTU = {'diesel': dict(NOx=4.41, CO=0.95, PM10=0.31, SOx=0.29),
            'petrol': dict(NOx=1.63, CO=0.99, PM10=0.10, SOx=0.084)}
GRID_T_MWH = 0.477
SCC_USD = 190.0
H = rc.H

rows = []
for fk in cases.FIRMS:
    for c in cases.CITIES:
        firm, tech = cases.make(fk, c)
        g = rc.typical_year(firm, tech, False); s = rc.typical_year(firm, tech, True)
        fuel = firm.fuel
        d_l = g['fuel_l'] - s['fuel_l']; d_grid = g['grid'] - s['grid']
        co2_fuel = d_l * CO2_KG_L[fuel] / 1000; co2_grid = d_grid * GRID_T_MWH / 1000
        r = dict(firm=firm.name, fuel=fuel, fuel_l_gen=g['fuel_l'], fuel_l_solar=s['fuel_l'], fuel_l_avoided=d_l,
                 grid_kwh_gen=g['grid'], grid_kwh_solar=s['grid'], grid_kwh_avoided=d_grid,
                 co2_t_fuel=co2_fuel, co2_t_grid=co2_grid, co2_t_total=co2_fuel + co2_grid,
                 co2_share_cut=(co2_fuel + co2_grid) / (g['fuel_l'] * CO2_KG_L[fuel] / 1000 + g['grid'] * GRID_T_MWH / 1000),
                 co2_t_15y=(co2_fuel + co2_grid) * H)
        for p, lb in LB_MMBTU[fuel].items():
            r[f'{p}_kg'] = d_l * HHV_MMBTU_L[fuel] * lb * 0.4536
        r['scc_usd_per_year'] = r['co2_t_total'] * SCC_USD
        rows.append(r)
df = pd.DataFrame(rows)
df.to_csv('results/emissions.csv', index=False)
pd.set_option('display.width', 250)
print({k: round(v, 3) for k, v in CO2_KG_L.items()}, {k: round(v, 4) for k, v in HHV_MMBTU_L.items()})
print(df[['firm', 'fuel_l_avoided', 'grid_kwh_avoided', 'co2_t_fuel', 'co2_t_grid', 'co2_t_total', 'co2_share_cut', 'NOx_kg', 'PM10_kg', 'scc_usd_per_year']].round(2))
