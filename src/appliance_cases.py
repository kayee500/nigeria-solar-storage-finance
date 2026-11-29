"""Nine cases with appliance-based stochastic load profiles (robustness test)."""
import sys; sys.path.insert(0, 'src')
import pandas as pd
import cases, run_case as rc
from appliance_profiles import build

rows = []
for fk in cases.FIRMS:
    prof = build(fk, seed={'shop': 1, 'clinic': 2, 'supermarket': 3}[fk])
    for c in cases.CITIES:
        firm, tech = cases.make(fk, c, firm=dict(profile=prof))
        s, _, _ = rc.run(firm, tech, label='Appliance-based load profiles')
        g = rc.typical_year.cache[(id(firm), id(tech), False)]; so = rc.typical_year.cache[(id(firm), id(tech), True)]
        rows.append(dict(case=firm.name, firm_key=fk, city=c, test='Appliance-based load profiles', kwh_day=g['demand'] / 365,
                         gen_h_solar=so['gen_h'], payback=s['simple_payback_y'], irr=s['project_irr_ngn'], npv_cash=s['npv_det_cash'],
                         **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES}, **{f'npvdet_{r}': s[f'npv_det_{r}'] for r in rc.ROUTES}))
df = pd.DataFrame(rows); df.to_csv('results/appliance_profiles.csv', index=False)
pd.set_option('display.width', 250)
print(df[['case', 'kwh_day', 'gen_h_solar', 'payback', 'irr', 'npv_cash', 'ploss_cash', 'ploss_usd_loan', 'ploss_pto_usd', 'ploss_pto_naira']].round(3).to_string())
