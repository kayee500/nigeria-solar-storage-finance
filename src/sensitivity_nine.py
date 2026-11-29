"""Robustness tests for the uncertain inputs, all nine cases (10,000 paths each)."""
import sys, time; sys.path.insert(0, 'src')
import pandas as pd
import cases, run_case as rc
from model import Finance

def scale_blocks(fk, k):
    return tuple((a, b, kw * k) for a, b, kw in cases.FIRMS[fk]['firm']['blocks'])

def variants(fk, c):
    base_capex = cases.make(fk, c)[1].package_ngn
    base_om = cases.make(fk, c)[1].gen_om_ngn_h
    return [
        ('Base case', {}, {}),
        ('Installed price +20%', dict(tech=dict(package_ngn=base_capex * 1.2)), {}),
        ('Energy use -25%', dict(firm=dict(blocks=scale_blocks(fk, 0.75))), {}),
        ('Energy use +25%', dict(firm=dict(blocks=scale_blocks(fk, 1.25))), {}),
        ('Generator upkeep -50%', dict(tech=dict(gen_om_ngn_h=base_om * 0.5)), {}),
        ('Generator upkeep +50%', dict(tech=dict(gen_om_ngn_h=base_om * 1.5)), {}),
        ('Fuel follows naira with lag (correlation -0.6)', {}, dict(corr=-0.6)),
        ('Partial fuel pass-through (0.7)', {}, dict(passthrough=0.7)),
        ('Higher exchange-rate volatility (30%)', {}, dict(fx_vol=0.30)),
        ('Grid tariffs fixed in naira', {}, dict(grid_index=False)),
        ('Higher dollar rates (loan 15%, fee 20%)', {}, dict(fin=Finance(usd_loan_rate=0.15, pto_usd_rate=0.20))),
    ]

rows = []; t0 = time.time()
for fk in cases.FIRMS:
    for c in cases.CITIES:
        for lab, over, kw in variants(fk, c):
            firm, tech = cases.make(fk, c, **{k: dict(v) for k, v in over.items()})
            s, _, _ = rc.run(firm, tech, label=lab, **kw)
            rows.append(dict(case=firm.name, firm_key=fk, city=c, test=lab, payback=s['simple_payback_y'],
                             irr=s['project_irr_ngn'], npv_cash=s['npv_det_cash'],
                             **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES}, **{f'npvdet_{r}': s[f'npv_det_{r}'] for r in rc.ROUTES}))
        print(firm.name, round(time.time() - t0), flush=True)
df = pd.DataFrame(rows); df.to_csv('results/sensitivity_nine.csv', index=False)
pd.set_option('display.width', 250)
print(df.groupby('test', sort=False)[['payback', 'irr', 'npv_cash'] + [f'ploss_{r}' for r in rc.ROUTES]].agg(['min', 'mean', 'max']).round(3).to_string())
