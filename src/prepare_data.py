"""Clean raw inputs into tidy files used by the model."""
import json, numpy as np, pandas as pd
from pathlib import Path
R = Path('data/raw'); P = Path('data/processed'); P.mkdir(exist_ok=True)

# 1. Exchange rate (CBN official central rate), daily -> monthly average
fx = pd.read_excel(R/'cbn/cbn_usd_ngn_2001_2026.xlsx')
fx['Currency'] = fx['Currency'].str.strip()
fx['Date'] = pd.to_datetime(fx['Date'])
fx = fx[fx.Currency == 'US DOLLAR'].drop_duplicates('Date').sort_values('Date')
fx[['Date', 'Central Rate']].rename(columns={'Date': 'date', 'Central Rate': 'ngn_per_usd'}).to_csv(P/'fx_daily.csv', index=False)
fxm = fx.set_index('Date')['Central Rate'].resample('MS').mean().rename('ngn_per_usd')
fxm.to_csv(P/'fx_monthly.csv')

# 2. Interest rates (CBN money market indicators), monthly
mm = pd.read_excel(R/'cbn/cbn_money_market_2006_2026.xlsx').replace('-', np.nan)
mm['date'] = pd.to_datetime(dict(year=mm.tyear, month=mm.tmonth, day=1))
cols = ['mpr', 'treasuryBill', 'primeLending', 'maxLending']
mm = mm.sort_values('date').set_index('date')[cols].apply(pd.to_numeric, errors='coerce')
# Documented data-entry error: prime lending Sep 2025 = 11.90 while adjacent months are ~18.9
mm.loc['2025-09-01', 'primeLending'] = np.nan
mm['primeLending'] = mm['primeLending'].interpolate()
mm.to_csv(P/'rates_monthly.csv')

# 3. Fuel prices (NBS Price Watch), monthly by state
rows = []
for fuel, fn in [('petrol', '_compiled_pms_history.csv'), ('diesel', '_compiled_ago_history.csv')]:
    d = pd.read_csv(R/'nbs_fuel'/fn)
    d = d[d.slug.isin(['lagos', 'kano', 'rivers'])]
    d['fuel'] = fuel
    rows.append(d[['period', 'slug', 'fuel', 'price_ngn_per_litre']])
fuel = pd.concat(rows)
fuel['date'] = pd.to_datetime(fuel.period + '-01')
fuel = fuel.pivot_table(index='date', columns=['fuel', 'slug'], values='price_ngn_per_litre')
fuel.columns = [f'{f}_{s}' for f, s in fuel.columns]
fuel.to_csv(P/'fuel_monthly.csv')

# 4. NASA POWER hourly (local solar time) -> local clock time (WAT, UTC+1)
LON = {'lagos': 3.38, 'kano': 8.52, 'portharcourt': 7.05}
for city, lon in LON.items():
    d = pd.read_csv(R/f'nasa/nasa_{city}_lst.csv', skiprows=10).replace(-999.0, np.nan)
    t = pd.to_datetime(dict(year=d.YEAR, month=d.MO, day=d.DY, hour=d.HR))
    # Local solar time leads WAT by (lon - 15)*4 minutes (negative here); shift to nearest hour
    shift_h = round((15 - lon) * 4 / 60)
    d['time_wat'] = t + pd.Timedelta(hours=shift_h)
    d = d[(t >= '2020-01-01') & (t < '2026-01-01')]
    d[['time_wat', 'ALLSKY_SFC_SW_DWN', 'T2M']].rename(columns={'ALLSKY_SFC_SW_DWN': 'ghi_wm2', 'T2M': 't2m_c'}).to_csv(P/f'solar_{city}.csv', index=False)
    print(city, 'clock shift hours', shift_h, 'rows', len(d), 'missing', int(d.ALLSKY_SFC_SW_DWN.isna().sum()))

print('FX last', fxm.index[-1].date(), round(fxm.iloc[-1], 1))
print('Rates last', mm.dropna(subset=['maxLending']).iloc[-1].to_dict())
print('Fuel last', fuel.index[-1].date(), fuel.iloc[-1].round(1).to_dict())
