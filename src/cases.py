"""The nine cases: three firm types in three cities."""
import sys, json
sys.path.insert(0, 'src')
import pandas as pd
from model import Firm, Tech, Finance
import run_case as rc

CITIES = {  # Band B non-MD tariff (NGN/kWh), NERC/DisCo, Nov 2026
    'lagos': ('Lagos', 62.48), 'kano': ('Kano', 65.29), 'portharcourt': ('Port Harcourt', 68.96)}

FIRMS = {
    'shop': dict(
        firm=dict(blocks=((0, 24, 0.12), (8, 21, 0.20), (10, 21, 0.10), (8, 18, 0.05), (18, 21, 0.12)),
                  open_from=8, open_to=21, fuel='petrol'),
        tech=dict()),                                           # defaults: Kasot 2.5 kVA, 3.5 kVA petrol set
    'clinic': dict(
        firm=dict(blocks=((0, 24, 0.8), (8, 18, 1.8), (18, 22, 0.8)), open_from=0, open_to=24, fuel='diesel'),
        # sized to the Kasot 24 kVA package; the 10 and 12 kVA packages are tested in sizing.py
        tech=dict(pv_kw=14.4, batt_kwh=30, inv_kva=24, package_ngn=14_000_000 * 1.075, inv_price_ngn=2_800_000,
                  gen_kw=12, gen_price_ngn=4_800_000, gen_life_h=15000, gen_om_ngn_h=500, petrol_factor=1.0)),
    'supermarket': dict(
        firm=dict(blocks=((0, 24, 1.5), (8, 21, 3.5)), open_from=0, open_to=24, fuel='diesel'),
        tech=dict(pv_kw=14.4, batt_kwh=30, inv_kva=24, package_ngn=14_000_000 * 1.075, inv_price_ngn=2_800_000,
                  gen_kw=16, gen_price_ngn=5_800_000, gen_life_h=15000, gen_om_ngn_h=600, petrol_factor=1.0)),
}
LABEL = {'shop': 'Small shop', 'clinic': 'Clinic', 'supermarket': 'Supermarket'}


def make(firm_key, city, **over):
    f = FIRMS[firm_key]
    fk = dict(f['firm']); fk.update(over.pop('firm', {}))
    tk = dict(f['tech']); tk.update(over.pop('tech', {}))
    firm = Firm(name=f'{LABEL[firm_key]}, {CITIES[city][0]}', city=city, tariff_ngn=CITIES[city][1], **fk)
    return firm, Tech(**tk)


if __name__ == '__main__':
    rows = []
    for fk in FIRMS:
        for c in CITIES:
            firm, tech = make(fk, c)
            s, res, e = rc.run(firm, tech, label='base')
            s['firm_key'] = fk; s['load_kwh_day'] = s['demand_kwh'] / 365
            rows.append(s)
            print(f"{firm.name:28s} payback {s['simple_payback_y']:.1f}  IRR {s['project_irr_ngn']:.1%}  "
                  f"NPV cash {s['npv_det_cash']/1e6:6.2f}m  USD-method {s['npv_usd_benchmark_ngn']/1e6:6.2f}m  "
                  f"P(loss) cash {s['mc_cash_prob_loss']:.1%} nloan {s['mc_naira_loan_prob_loss']:.1%} "
                  f"uloan {s['mc_usd_loan_prob_loss']:.1%} ptoN {s['mc_pto_naira_prob_loss']:.1%} ptoU {s['mc_pto_usd_prob_loss']:.1%}")
    pd.DataFrame(rows).to_csv('results/nine_cases.csv', index=False)
