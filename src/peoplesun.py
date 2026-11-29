"""Summaries from the PeopleSuN 2021 enterprise survey (Harvard Dataverse, doi:10.7910/DVN/GTNEJD).
Used to check (1) grid supply hours, (2) small-shop energy use, (3) generator size and fuel use."""
import pandas as pd, numpy as np
R = 'data/raw/peoplesun/'
e = pd.read_csv(R + 'peoplesun_ent_anon.csv', low_memory=False).copy()
a = pd.read_csv(R + 'peoplesun_entapps_anon.csv')
src = e.q301.astype(str).str.split()
e['on_grid'] = src.apply(lambda l: '1' in l)
typ = e.q201.astype(str).str.split()
e['retail'] = typ.apply(lambda l: any(x in l for x in ['1', '2', '6', '7', '8', '10']))   # food and retail shops
# appliance energy: survey hours x assumed wattages (W); fridge/freezer assumed 1.5 kWh a day
W = {'Light bulb': 20, 'Fan': 60, 'Television': 80, 'Laptop / Computer': 60, 'Radio': 10, 'Mobile phone charger': 5}
a['kwh'] = a.q402.map(W) * a.q402_1.clip(upper=50) * (a.q402_2 + a.q402_3) / 1000
e = e.set_index('entid'); e['kwh_day'] = a.groupby('entid').kwh.sum().reindex(e.index).fillna(0) + e.q403__2.fillna(0) * 1.5
t = lambda c: pd.to_datetime(e[c].str[:8], format='%H:%M:%S')
e['open_h'] = (t('q204_2') - t('q204_1')).dt.total_seconds() / 3600
pet = {'Kano': 160.8, 'Rivers': 164.8}   # NBS petrol price, Sept 2021, naira per litre
rows = []
for st in ['Kano', 'Rivers', 'All states']:
    s = e if st == 'All states' else e[e.state == st]
    g = s[s.on_grid]; r = s[s.retail]; rf = r[r.q403__2 == 1]
    gen = s[(s.q305_6 > 0) & (s.q305_1 > 0) & (s.q305_4 <= 3)]
    p = pet.get(st, 163.0)
    rows.append(dict(state=st, firms=len(s), share_on_grid=s.on_grid.mean(),
                     grid_h_median=g.q307_3.median(), grid_h_p25=g.q307_3.quantile(.25), grid_h_p75=g.q307_3.quantile(.75),
                     outage_days_week_median=g.q307_4.median(),
                     retail_firms=len(r), retail_kwh_day_median=r.kwh_day.median(),
                     retail_fridge_kwh_day_median=rf.kwh_day.median(), retail_open_h_median=r.open_h.median(),
                     gen_kva_median=s.q305_4.median(), gen_hours_day_median=s.q305_1.median(),
                     gen_cost_month_median=s.q305_6.median(),
                     implied_litres_per_hour_small_gen=(gen.q305_6 / p / (gen.q305_1 * 30)).median()))
df = pd.DataFrame(rows); df.to_csv('results/peoplesun_summary.csv', index=False)
print(df.T.round(2).to_string())
