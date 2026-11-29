"""Nine cases with grid supply hours calibrated to the generator share of electricity reported in the
World Bank Enterprise Survey 2025 (medians: Lagos 40%, North West 60%, South South 70%).
For a firm that uses power around the clock, these shares correspond in the model to about
14, 8 and 5 hours of grid supply a day (see src/gen_share_map in the paper appendix)."""
import sys; sys.path.insert(0, 'src')
import pandas as pd
import cases, run_case as rc
HOURS = {'lagos': 14, 'kano': 8, 'portharcourt': 5}   # Lagos: firms in the main business city (40% from generators)
rows = []
for fk in cases.FIRMS:
    for c, gh in HOURS.items():
        firm, tech = cases.make(fk, c, firm=dict(grid_hours=gh))
        s, _, _ = rc.run(firm, tech, label='ES-calibrated')
        g = rc.typical_year.cache[(id(firm), id(tech), False)]
        rows.append(dict(case=firm.name, grid_hours=gh, gen_share=g['gen'] / g['demand'], payback=s['simple_payback_y'],
                         irr=s['project_irr_ngn'], npv_cash=s['npv_det_cash'], npv_usd_method=s['npv_usd_benchmark_ngn'],
                         **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES}))
df = pd.DataFrame(rows); df.to_csv('results/calibrated_grid.csv', index=False)
pd.set_option('display.width', 250); print(df.round(3).to_string())
