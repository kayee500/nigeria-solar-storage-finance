"""Value and risk of switching as grid supply improves (Lagos, all three firm types)."""
import sys; sys.path.insert(0, 'src')
import pandas as pd
import cases, run_case as rc
rows = []
for fk in cases.FIRMS:
    for gh in [4, 6, 8, 10, 12, 14, 16, 18, 20, 22]:
        firm, tech = cases.make(fk, 'lagos', firm=dict(grid_hours=gh))
        s, _, _ = rc.run(firm, tech, label=f'{gh}h')
        g = rc.typical_year.cache[(id(firm), id(tech), False)]
        rows.append(dict(firm_key=fk, grid_hours=gh, gen_share=g['gen'] / g['demand'], payback=s['simple_payback_y'],
                         npv_cash=s['npv_det_cash'], **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES}))
df = pd.DataFrame(rows); df.to_csv('results/grid_curve_lagos.csv', index=False)
print(df.round(3).to_string())
