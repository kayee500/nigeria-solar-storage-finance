"""Installed prices from local suppliers in Kano and Port Harcourt (robustness test).
A linear price model (non-negative least squares: price = a*kW of panels + b*kWh of battery + c*kVA of inverter)
is fitted to 19 standard-brand installed packages from Lagos, Kano and Port Harcourt (data/raw/prices/
installed_packages_2026.csv). Each city's price for our two package sizes is the model prediction times the
city's average ratio of quoted to predicted prices. Lagos keeps the Kasot price used in the base case."""
import sys; sys.path.insert(0, 'src')
import numpy as np, pandas as pd
from scipy.optimize import nnls
import cases, run_case as rc

d = pd.read_csv('data/raw/prices/installed_packages_2026.csv')
std = d[~d.brand_tier.str.startswith('premium')]
X = std[['pv_kw', 'batt_kwh', 'inv_kva']].values; y = std.price_ngn.values
b, _ = nnls(X, y); pred = X @ b
r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
ratio = (std.price_ngn / pred).groupby(std.city).mean()
SIZE = {'shop': (1.8, 5, 2.5), 'clinic': (14.4, 30, 24), 'supermarket': (14.4, 30, 24)}
CITY = {'kano': 'Kano', 'portharcourt': 'Port Harcourt'}
price = {(fk, c): float(np.dot(b, SIZE[fk]) * ratio[CITY[c]]) for fk in SIZE for c in CITY}
print('coefficients per kW, kWh, kVA:', np.round(b), 'R2', round(r2, 3), 'n', len(std))
print('city ratios:', ratio.round(3).to_dict())

rows = []
for fk in cases.FIRMS:
    for c in cases.CITIES:
        firm, tech = cases.make(fk, c)
        base = tech.package_ngn
        if c in CITY:
            firm, tech = cases.make(fk, c, tech=dict(package_ngn=price[(fk, c)]))
        s, _, _ = rc.run(firm, tech, label='Local installed prices')
        rows.append(dict(case=firm.name, firm_key=fk, city=c, test='Local installed prices (Kano, Port Harcourt)',
                         capex_base=base, capex=tech.package_ngn, payback=s['simple_payback_y'], irr=s['project_irr_ngn'],
                         npv_cash=s['npv_det_cash'], **{f'ploss_{r}': s[f'mc_{r}_prob_loss'] for r in rc.ROUTES},
                         **{f'npvdet_{r}': s[f'npv_det_{r}'] for r in rc.ROUTES}))
out = pd.DataFrame(rows); out.to_csv('results/local_prices.csv', index=False)
pd.DataFrame({'coef': ['per_kW_pv', 'per_kWh_batt', 'per_kVA_inv', 'r2', 'n'], 'value': list(b) + [r2, len(std)]}).to_csv('results/price_model.csv', index=False)
pd.set_option('display.width', 250)
print(out[['case', 'capex_base', 'capex', 'payback', 'npv_cash', 'ploss_cash', 'ploss_pto_usd']].round(3).to_string())
