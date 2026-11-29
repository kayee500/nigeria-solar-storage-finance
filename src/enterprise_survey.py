"""World Bank Enterprise Survey, Nigeria 2025 (firm-level file; not redistributed, see README).
Grid outage hours and generator reliance by region. Weights: wmedian (World Bank recommended)."""
import pandas as pd, numpy as np
f = 'data/raw/es_microdata/Nigeria-2025-full-data.dta'
d = pd.read_stata(f, convert_categoricals=False)
c = pd.read_stata(f, convert_categoricals=True)
d['region'] = c['a2'].astype(str); d['size'] = c['a6a'].astype(str); d['sector'] = c['a4a'].astype(str)
d['main_city'] = c['a3c'].astype(str)
neg = lambda s: s.where(s >= 0)
out = neg(d.c7); dur = neg(d.c8a).fillna(0) + neg(d.c8b).fillna(0) / 60
dur = dur.where(neg(d.c8a).notna() | neg(d.c8b).notna())
d['outages_month'] = np.where(d.c6 == 2, 0, out)          # c6: 1 yes, 2 no
d['dur_h'] = np.where(d.c6 == 2, 0, dur)
d['outage_h_day'] = (d.outages_month * d.dur_h / 30).clip(upper=24)
d['gen'] = np.where(d.c10.isin([1, 2]), (d.c10 == 1).astype(float), np.nan)
d['gen_share'] = neg(d.c11)
d['elec_obstacle_major'] = np.where(d.c30a >= 0, (d.c30a >= 3).astype(float), np.nan)

def wq(x, w, q):
    m = x.notna() & w.notna(); x, w = x[m].values, w[m].values; o = np.argsort(x); x, w = x[o], w[o]
    cw = np.cumsum(w) / w.sum(); return float(np.interp(q, cw, x))
def wm(x, w):
    m = x.notna() & w.notna(); return float(np.average(x[m], weights=w[m]))

rows = []
for reg, s in [('Nigeria', d)] + list(d.groupby('region')):
    w = s.wmedian
    rows.append(dict(region=reg, firms=len(s), share_outages=wm((s.c6 == 1).astype(float).where(s.c6 > 0), w),
                     outages_month_median=wq(s.outages_month, w, .5), duration_h_median=wq(s.dur_h, w, .5),
                     outage_h_day_mean=wm(s.outage_h_day, w), outage_h_day_median=wq(s.outage_h_day, w, .5),
                     outage_h_day_p75=wq(s.outage_h_day, w, .75),
                     share_gen=wm(s.gen, w), gen_share_elec_median=wq(s.gen_share, w, .5), gen_share_elec_mean=wm(s.gen_share, w),
                     share_major_obstacle=wm(s.elec_obstacle_major, w)))
df = pd.DataFrame(rows); df.to_csv('results/enterprise_survey_2025.csv', index=False)
pd.set_option('display.width', 250); print(df.round(2).to_string())
print(c['a3c'].value_counts().to_dict()); print(c['c30a'].value_counts().to_dict())
small = d[d['size'] == 'Small']
print('small firms, by region: gen share median', small.groupby('region').apply(lambda s: wq(s.gen_share, s.wmedian, .5)).round(0).to_dict())
