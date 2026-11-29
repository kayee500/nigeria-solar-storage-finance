"""Robustness: a small shop calibrated to the PeopleSuN 2021 enterprise survey (Kano and Rivers retail firms).
Survey medians for retail firms that own a fridge: about 2.1 kWh a day, open 13 hours, generator 2 to 3 kVA.
Reported grid supply (2021, peri-urban firms): median 2 hours a day in Kano and 5 hours a day in Rivers."""
import sys; sys.path.insert(0, 'src')
import pandas as pd
import cases, run_case as rc
rows = []
for c in ['kano', 'portharcourt', 'lagos']:
    for gh in [16, 8, 4]:
        firm, tech = cases.make('shop', c, firm=dict(blocks=((0, 24, 0.0625), (8, 21, 0.046)), grid_hours=gh),
                                tech=dict(gen_kw=1.6))
        s, _, _ = rc.run(firm, tech, label=f'survey shop {gh}h')
        rows.append(dict(city=c, grid_hours=gh, kwh_day=s['demand_kwh'] / 365, gen_h=s['gen_h_G'], fuel_l=s['fuel_l_G'],
                         payback=s['simple_payback_y'], irr=s['project_irr_ngn'], npv_cash=s['npv_det_cash'],
                         **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES}))
df = pd.DataFrame(rows); df.to_csv('results/survey_shop.csv', index=False)
pd.set_option('display.width', 250); print(df.round(3).to_string())
