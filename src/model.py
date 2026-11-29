"""Generator versus solar-plus-storage for a Nigerian firm: hourly dispatch, cash flows,
financing routes and Monte Carlo currency risk.

All money is nominal naira unless the name ends in _usd. Year 0 is the investment year
(end of 2026); operating years are 1..H.
"""
from dataclasses import dataclass, field
import numpy as np
import pandas as pd

P = 'data/processed/'


# ---------------------------------------------------------------- market inputs
def market_inputs(city_fuel='lagos', fuel='petrol'):
    fx_d = pd.read_csv(P + 'fx_daily.csv', parse_dates=['date']).set_index('date')['ngn_per_usd']
    fx_m = pd.read_csv(P + 'fx_monthly.csv', index_col=0, parse_dates=True)['ngn_per_usd']
    fu = pd.read_csv(P + 'fuel_monthly.csv', index_col=0, parse_dates=True)[f'{fuel}_{city_fuel}']
    rates = pd.read_csv(P + 'rates_monthly.csv', index_col=0, parse_dates=True)
    usd_fuel = (fu / fx_m).dropna()
    last12 = usd_fuel.iloc[-12:]
    r = np.log(usd_fuel['2024-10':]).diff().dropna()
    lr = rates.dropna(subset=['maxLending']).iloc[-1]
    return dict(
        fx0=float(fx_d.iloc[-1]), fx0_date=str(fx_d.index[-1].date()),
        fuel_usd_avg12=float(last12.mean()), fuel_usd_latest=float(usd_fuel.iloc[-1]),
        fuel_ngn_latest=float(fu.dropna().iloc[-1]), fuel_latest_date=str(fu.dropna().index[-1].date()),
        fuel_usd_vol=float(r.std() * np.sqrt(12)),
        tbill=float(lr.treasuryBill) / 100, max_lending=float(lr.maxLending) / 100,
        rates_date=str(lr.name.date()),
    )


# ---------------------------------------------------------------- firm and technology
@dataclass
class Firm:
    name: str = 'Small retail shop, Lagos'
    city: str = 'lagos'
    # load blocks: (from_hour, to_hour, kW); a block with from == to == 0 runs all day
    blocks: tuple = ((0, 24, 0.12), (8, 21, 0.20), (10, 21, 0.10), (8, 18, 0.05), (18, 21, 0.12))
    open_from: int = 8           # hours in which the firm needs power (generator runs if grid is off)
    open_to: int = 21
    grid_hours: float = 16.0     # Band B minimum supply per day
    tariff_ngn: float = 62.48    # Band B non-MD tariff, NGN/kWh (Ikeja Electric, Nov 2026)
    fuel: str = 'petrol'
    profile: object = None       # optional (days x 24) array of hourly kW; overrides blocks (appliance-based profiles)

    def load_profile(self):
        h = np.arange(24)
        kw = np.zeros(24)
        for a, b, p in self.blocks:
            kw += ((h >= a) & (h < b)) * p
        open_ = (h >= self.open_from) & (h < self.open_to)
        return kw, open_


@dataclass
class Tech:
    pv_kw: float = 1.8            # Kasot 2.5 kVA package: 3 x 600 W
    batt_kwh: float = 5.0         # nominal LiFePO4
    dod: float = 0.80             # usable share
    rte: float = 0.92             # round-trip efficiency
    inv_kva: float = 2.5
    pv_derate: float = 0.85       # wiring, soiling, inverter, mismatch
    temp_coef: float = -0.004     # per deg C above 25
    pv_degr: float = 0.005        # per year
    package_ngn: float = 2_750_000 * 1.075   # Kasot 2.5 kVA installed, Lagos, + 7.5% VAT
    batt_repl_year: int = 10
    batt_price_ngn_kwh: float = 242_000      # median online LiFePO4 price, Nov 2026
    inv_price_ngn: float = 300_000           # 2.5 kVA hybrid inverter (estimate below 3.5 kVA median)
    om_share: float = 0.01                   # solar O&M per year, share of capex
    batt_usd_decline: float = 0.03           # real annual fall in battery price (IRENA trend, conservative)
    # generator
    gen_kw: float = 2.8           # 3.5 kVA petrol set at 0.8 pf
    gen_price_ngn: float = 390_000          # median 3.3-3.5 kVA petrol listing, Nov 2026
    gen_life_h: float = 5000
    gen_om_ngn_h: float = 250               # oil, plugs, servicing per run hour (2026 prices)
    fuel_a: float = 0.08145       # L/h per kW rated (HOMER default)
    fuel_b: float = 0.246         # L/h per kW output (HOMER default)
    petrol_factor: float = 1.6    # small petrol sets vs diesel curve (assumption, tested)


# ---------------------------------------------------------------- hourly simulation (one typical year)
def pv_output(city, tech, year=None):
    s = pd.read_csv(P + f'solar_{city}.csv', parse_dates=['time_wat'])
    if year:
        s = s[s.time_wat.dt.year == year]
        # the clock-time shift can leave the first or last hour of the year outside the window;
        # reindex to a complete clock-time year (missing hours are night hours, set to zero)
        full = pd.date_range(f'{year}-01-01', f'{year}-12-31 23:00', freq='h')
        s = s.set_index('time_wat').reindex(full).fillna({'ghi_wm2': 0}).ffill().bfill()
        s = s.rename_axis('time_wat').reset_index()
    tcell = s.t2m_c + 0.03 * s.ghi_wm2
    kw = tech.pv_kw * s.ghi_wm2 / 1000 * tech.pv_derate * (1 + tech.temp_coef * (tcell - 25))
    return s.time_wat.values, kw.clip(lower=0).values


def grid_availability(n_days, hours_on, rng):
    """Daily outages in blocks (median ~3 h, World Bank Enterprise Survey 2025), totalling 24-hours_on."""
    avail = np.ones((n_days, 24), bool)
    off_total = 24 - hours_on
    for d in range(n_days):
        off = int(round(rng.normal(off_total, 2)))
        off = min(max(off, 0), 20)
        while off > 0:
            dur = min(off, int(rng.integers(2, 5)))
            start = int(rng.integers(0, 24))
            idx = (start + np.arange(dur)) % 24
            new = avail[d, idx].sum()
            avail[d, idx] = False
            off -= max(new, 1)
    return avail.ravel()


def dispatch(firm, tech, year=2024, seed=1, with_solar=True, keep_backup=True):
    t, pv = pv_output(firm.city, tech, year)
    n = len(pv)
    kw24, open24 = firm.load_profile()
    load = np.tile(kw24, n // 24)
    if firm.profile is not None:
        load = np.resize(np.asarray(firm.profile).ravel(), n)
    is_open = np.tile(open24, n // 24)
    grid = grid_availability(n // 24, firm.grid_hours, np.random.default_rng(seed))
    if not with_solar:
        pv = np.zeros(n)
    cap = tech.batt_kwh * tech.dod if with_solar else 0.0
    eff = np.sqrt(tech.rte)
    soc = cap * 0.5
    out = dict(grid=0.0, gen=0.0, gen_h=0.0, fuel_l=0.0, pv_used=0.0, unserved=0.0, served=0.0,
               unserved_open=0.0, curtailed=0.0)
    for i in range(n):
        L = load[i]
        p = min(pv[i], tech.inv_kva * 0.8 if with_solar else 0)
        use = min(p, L); L -= use; out['pv_used'] += use
        surplus = p - use
        if surplus > 0:
            ch = min(surplus * eff, cap - soc); soc += ch
            out['curtailed'] += surplus - ch / eff if eff else surplus
        if L > 0 and grid[i]:
            out['grid'] += L; L = 0
        if L > 0 and soc > 0:
            d = min(L, soc * eff); soc -= d / eff; L -= d
        if L > 0 and is_open[i] and (keep_backup or not with_solar):
            out['gen'] += L; out['gen_h'] += 1
            out['fuel_l'] += (tech.fuel_a * tech.gen_kw + tech.fuel_b * L) * tech.petrol_factor
            L = 0
        if L > 0:
            out['unserved'] += L
            out['unserved_open'] += L * is_open[i]
    out['demand'] = load.sum()
    out['served'] = out['demand'] - out['unserved']
    return out


# ---------------------------------------------------------------- cash flows along one FX / fuel path
def annual_costs(op, tech, firm, fx, fuel_usd, fx0, with_solar, H, grid_index=True, passthrough=1.0):
    """Nominal naira cost per year 1..H for one option along given paths (arrays of length H+1, index 0 = today)."""
    idx = fx / fx0                                   # imported-cost index
    fuel_ngn = fuel_usd * fx0 * idx ** passthrough   # import-parity fuel price (passthrough=1: full)
    tariff = firm.tariff_ngn * (idx if grid_index else np.ones_like(idx))
    cost = np.zeros(H + 1)
    run_h = 0.0
    for y in range(1, H + 1):
        degr = (1 - tech.pv_degr) ** (y - 1) if with_solar else 1
        # PV degradation shifts a small share of energy back to grid/generator (approximation)
        extra = op['pv_used'] * (1 - degr)
        grid_kwh = op['grid'] + extra * op['grid'] / max(op['grid'] + op['gen'], 1e-9)
        gen_kwh = op['gen'] + extra * op['gen'] / max(op['grid'] + op['gen'], 1e-9)
        fuel_l = op['fuel_l'] * (gen_kwh / op['gen'] if op['gen'] else 1)
        c = grid_kwh * tariff[y] + fuel_l * fuel_ngn[y] + op['gen_h'] * tech.gen_om_ngn_h * idx[y]
        run_h += op['gen_h']
        while run_h >= tech.gen_life_h:              # generator replacement
            c += tech.gen_price_ngn * idx[y]; run_h -= tech.gen_life_h
        if with_solar:
            c += tech.om_share * tech.package_ngn * idx[y]
            if y == tech.batt_repl_year:
                real = (1 - tech.batt_usd_decline) ** y
                c += (tech.batt_price_ngn_kwh * tech.batt_kwh * real + tech.inv_price_ngn) * idx[y]
        cost[y] = c
    return cost


def loan_schedule(principal, rate, years, H):
    """Equal annual payments; returns payment per year (index 0 unused)."""
    pay = np.zeros(H + 1)
    if principal <= 0:
        return pay
    a = principal * rate / (1 - (1 + rate) ** -years)
    pay[1:years + 1] = a
    return pay


@dataclass
class Finance:
    us_rf: float = 0.045           # US 10-year Treasury, approx.
    erp_nigeria: float = 0.1264    # Damodaran total equity risk premium, Jan 2026
    us_infl: float = 0.025
    debt_share: float = 0.70
    ngn_loan_years: int = 3
    usd_loan_rate: float = 0.10
    usd_loan_years: int = 5
    usd_benchmark_rate: float = 0.08   # fixed US dollar rate used in feasibility studies
    pto_years: int = 5
    pto_usd_rate: float = 0.12         # IRENA (2025) cost of capital for solar PV in Africa


def scenario_rates(mkt, fin):
    # Market-implied expected depreciation (interest parity): (1 + naira T-bill) / (1 + US rate) - 1
    dep = (1 + mkt['tbill']) / (1 + fin.us_rf) - 1
    coe_usd = fin.us_rf + fin.erp_nigeria
    coe_ngn = (1 + coe_usd) * (1 + dep) - 1
    return dep, coe_usd, coe_ngn


def simulate_paths(mkt, n, H, fx_drift, fx_vol, fuel_vol, fuel_start_usd, seed=7, corr=0.0):
    rng = np.random.default_rng(seed)
    z1 = rng.standard_normal((n, H))
    z2 = corr * z1 + np.sqrt(1 - corr ** 2) * rng.standard_normal((n, H))
    mu = np.log(1 + fx_drift) - 0.5 * fx_vol ** 2      # so that E[FX_t] grows at fx_drift
    fx = mkt['fx0'] * np.exp(np.cumsum(mu + fx_vol * z1, axis=1))
    fu = fuel_start_usd * np.exp(np.cumsum(-0.5 * fuel_vol ** 2 + fuel_vol * z2, axis=1))
    fx = np.hstack([np.full((n, 1), mkt['fx0']), fx])
    fu = np.hstack([np.full((n, 1), fuel_start_usd), fu])
    return fx, fu


def npv(cf, r):
    return float(np.sum(cf / (1 + r) ** np.arange(len(cf))))


def irr(cf):
    lo, hi = -0.99, 5.0
    f = lambda r: np.sum(cf / (1 + r) ** np.arange(len(cf)))
    if f(lo + 1e-6) * f(hi) > 0:
        return np.nan
    for _ in range(200):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    return m
