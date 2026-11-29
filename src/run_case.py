"""Run one case (city x firm) for all financing routes, deterministic and Monte Carlo."""
import json, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'src')
from model import *

H = 15
N = 10_000
YEARS = range(2020, 2026)
ROUTES = ('cash', 'naira_loan', 'usd_loan', 'pto_naira', 'pto_usd')


def typical_year(firm, tech, with_solar):
    runs = [dispatch(firm, tech, y, seed=y, with_solar=with_solar) for y in YEARS]
    return {k: float(np.mean([r[k] for r in runs])) for k in runs[0]}


def evaluate(firm, tech, fin, mkt, fx, fu, grid_index=True, passthrough=1.0):
    """Returns dict of equity cash-flow arrays (one per route) along a single path."""
    g = typical_year.cache[(id(firm), id(tech), False)]
    s = typical_year.cache[(id(firm), id(tech), True)]
    cost_g = annual_costs(g, tech, firm, fx, fu, mkt['fx0'], False, H, grid_index, passthrough)
    cost_s = annual_costs(s, tech, firm, fx, fu, mkt['fx0'], True, H, grid_index, passthrough)
    savings = cost_g - cost_s                       # operating savings of switching, year 1..H
    capex = tech.package_ngn
    project = savings.copy(); project[0] = -capex
    out = {'project': project}
    # cash purchase = project cash flow
    out['cash'] = project
    # naira loan: debt_share of capex at max lending rate
    D = fin.debt_share * capex
    pay = loan_schedule(D, mkt['max_lending'], fin.ngn_loan_years, H)
    eq = savings - pay; eq[0] = -(capex - D)
    out['naira_loan'] = eq
    # US dollar loan: same principal converted at today's rate; repaid in dollars at future rates
    pay_usd = loan_schedule(D / mkt['fx0'], fin.usd_loan_rate, fin.usd_loan_years, H)
    eq = savings - pay_usd * fx; eq[0] = -(capex - D)
    out['usd_loan'] = eq
    # pay-to-own, no deposit: provider finances 100% over fin.pto_years and the firm owns the system after
    # (a) fee fixed in naira: provider carries the currency risk and prices at the naira lending rate
    fee = loan_schedule(capex, mkt['max_lending'], fin.pto_years, H)
    eq = savings - fee; eq[0] = 0.0
    out['pto_naira'] = eq
    # (b) fee indexed to the US dollar: firm carries the currency risk; provider prices at a dollar rate
    fee_usd = loan_schedule(capex / mkt['fx0'], fin.pto_usd_rate, fin.pto_years, H)
    eq = savings - fee_usd * fx; eq[0] = 0.0
    out['pto_usd'] = eq
    out['cost_g'] = cost_g; out['cost_s'] = cost_s
    return out


typical_year.cache = {}


def run(firm, tech, fin=Finance(), fuel=None, fx_vol=0.222, label='base', fuel_start='avg12', grid_index=True, passthrough=1.0, corr=0.0, n=None):
    fuel = fuel or firm.fuel
    mkt = market_inputs(firm.city if firm.city != 'portharcourt' else 'rivers', fuel)
    for ws in (False, True):
        typical_year.cache[(id(firm), id(tech), ws)] = typical_year(firm, tech, ws)
    dep, coe_usd, coe_ngn = scenario_rates(mkt, fin)
    fuel0 = mkt['fuel_usd_avg12'] if fuel_start == 'avg12' else mkt['fuel_usd_latest']

    # ---- A. the textbook US-dollar appraisal: costs in dollars at today's prices, fixed 8% rate, no FX risk
    flat_fx = np.full(H + 1, mkt['fx0']); flat_fu = np.full(H + 1, fuel0)
    d = evaluate(firm, tech, fin, mkt, flat_fx, flat_fu, grid_index, passthrough)
    usd_npv = npv(d['project'] / mkt['fx0'], fin.usd_benchmark_rate)

    # ---- B. expected path in naira (depreciation at the market-implied rate)
    exp_fx = mkt['fx0'] * (1 + dep) ** np.arange(H + 1)
    e = evaluate(firm, tech, fin, mkt, exp_fx, flat_fu, grid_index, passthrough)
    det = {r: npv(e[r], coe_ngn) for r in ROUTES}
    proj_irr = irr(e['project'])

    # ---- C. Monte Carlo over exchange-rate and fuel-price paths
    n = n or N
    fx_p, fu_p = simulate_paths(mkt, n, H, dep, fx_vol, mkt['fuel_usd_vol'], fuel0, corr=corr)
    res = {r: np.empty(n) for r in ROUTES}
    for i in range(n):
        o = evaluate(firm, tech, fin, mkt, fx_p[i], fu_p[i], grid_index, passthrough)
        for r in res:
            res[r][i] = npv(o[r], coe_ngn)

    g = typical_year.cache[(id(firm), id(tech), False)]
    s = typical_year.cache[(id(firm), id(tech), True)]
    yr1 = {'gen_cost_y1': e['cost_g'][1], 'solar_cost_y1': e['cost_s'][1]}
    summary = dict(
        label=label, firm=firm.name, city=firm.city, fuel=fuel,
        fx0=mkt['fx0'], fx0_date=mkt['fx0_date'], fuel_usd_start=fuel0,
        fuel_ngn_start=fuel0 * mkt['fx0'], fuel_usd_vol=mkt['fuel_usd_vol'], fx_vol=fx_vol,
        tbill=mkt['tbill'], max_lending=mkt['max_lending'], exp_depreciation=dep,
        coe_usd=coe_usd, coe_ngn=coe_ngn,
        capex=tech.package_ngn, demand_kwh=g['demand'],
        gen_kwh_G=g['gen'], gen_h_G=g['gen_h'], fuel_l_G=g['fuel_l'], grid_kwh_G=g['grid'],
        gen_kwh_S=s['gen'], fuel_l_S=s['fuel_l'], grid_kwh_S=s['grid'], pv_used_S=s['pv_used'],
        unserved_G=g['unserved'], unserved_S=s['unserved'], **yr1,
        simple_payback_y=tech.package_ngn / (e['cost_g'][1] - e['cost_s'][1]),
        project_irr_ngn=proj_irr,
        npv_usd_benchmark=usd_npv,
        npv_usd_benchmark_ngn=usd_npv * mkt['fx0'],
        **{f'npv_det_{r}': v for r, v in det.items()},
        **{f'mc_{r}_{k}': v for r in res for k, v in dict(
            mean=res[r].mean(), p5=np.percentile(res[r], 5), p50=np.median(res[r]),
            p95=np.percentile(res[r], 95), prob_loss=(res[r] < 0).mean()).items()},
    )
    return summary, res, e


if __name__ == '__main__':
    firm, tech = Firm(), Tech()
    summ, res, e = run(firm, tech)
    pd.DataFrame({k: v for k, v in res.items()}).to_csv('results/lagos_shop_mc.csv', index=False)
    json.dump(summ, open('results/lagos_shop_summary.json', 'w'), indent=1, default=float)
    for k, v in summ.items():
        print(f'{k:28s} {v:,.3f}' if isinstance(v, float) else f'{k:28s} {v}')
