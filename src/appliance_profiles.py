"""Appliance-based stochastic load profiles, following the bottom-up approach of RAMP (Lombardi et al., 2019):
each appliance has a number, a rated power, a daily use time with random variation, a window in which it is
used and, for compressors, an average duty cycle. Use is drawn day by day, so profiles vary from day to day.
Appliance lists and ratings are assumptions; shop hours of use follow the PeopleSuN 2021 survey medians."""
import numpy as np

# (name, number, watts, hours a day, window start, window end, duty, random variation of hours)
SHOP = [
    ('LED lamps', 6, 15, 13, 8, 21, 1.0, 0.1), ('Outdoor light', 2, 20, 10, 19, 29, 1.0, 0.1),
    ('Ceiling or standing fans', 2, 60, 10, 9, 21, 1.0, 0.3), ('Display fridge', 1, 150, 24, 0, 24, 0.5, 0.0),
    ('Chest freezer', 1, 120, 24, 0, 24, 0.6, 0.0), ('Television', 1, 80, 6, 10, 21, 1.0, 0.4),
    ('Phone charging', 5, 5, 4, 8, 21, 1.0, 0.5), ('POS terminal and router', 1, 20, 13, 8, 21, 1.0, 0.1),
    ('Radio or speaker', 1, 30, 8, 9, 21, 1.0, 0.4),
]
CLINIC = [
    ('LED lamps', 20, 15, 14, 6, 24, 1.0, 0.1), ('Security lights', 4, 20, 12, 18, 30, 1.0, 0.05),
    ('Ceiling fans', 8, 60, 12, 8, 24, 1.0, 0.3), ('Air conditioners (1 HP)', 2, 900, 9, 9, 19, 0.7, 0.3),
    ('Vaccine and blood fridges', 2, 100, 24, 0, 24, 0.5, 0.0), ('Oxygen concentrator', 1, 300, 8, 0, 24, 1.0, 0.5),
    ('Autoclave or steriliser', 1, 2000, 1.5, 8, 18, 1.0, 0.5), ('Laboratory analysers and centrifuge', 1, 350, 4, 8, 17, 1.0, 0.4),
    ('Microscope', 1, 30, 6, 8, 17, 1.0, 0.3), ('Computers and printer', 3, 70, 10, 8, 20, 1.0, 0.2),
    ('Water pump', 1, 750, 1.5, 6, 18, 1.0, 0.4), ('Television', 1, 80, 10, 8, 22, 1.0, 0.3),
]
SUPERMARKET = [
    ('Display chillers', 3, 400, 24, 0, 24, 0.6, 0.0), ('Chest freezers', 4, 150, 24, 0, 24, 0.6, 0.0),
    ('Bottle coolers', 2, 300, 24, 0, 24, 0.6, 0.0), ('LED lamps', 40, 18, 13, 8, 21, 1.0, 0.05),
    ('Security lights', 6, 20, 11, 19, 30, 1.0, 0.05), ('Air conditioners (1.5 HP)', 2, 1300, 13, 8, 21, 0.7, 0.2),
    ('Fans', 4, 60, 13, 8, 21, 1.0, 0.3), ('POS terminals and computers', 4, 80, 13, 8, 21, 1.0, 0.1),
    ('CCTV', 1, 60, 24, 0, 24, 1.0, 0.0),
]
LISTS = {'shop': SHOP, 'clinic': CLINIC, 'supermarket': SUPERMARKET}


def build(firm_key, days=366, seed=0):
    rng = np.random.default_rng(seed)
    prof = np.zeros(days * 24 + 24)
    for name, num, w, hrs, a, b, duty, var in LISTS[firm_key]:
        span = b - a
        for d in range(days):
            for _ in range(num):
                h = min(span, max(0.0, hrs * (1 + rng.uniform(-var, var))))
                if h >= span:
                    start = a
                else:
                    start = a + rng.uniform(0, span - h)
                # spread use over the hours it covers (fractional first and last hour)
                t0, t1 = d * 24 + start, d * 24 + start + h
                for hr in range(int(np.floor(t0)), int(np.ceil(t1))):
                    frac = min(t1, hr + 1) - max(t0, hr)
                    if frac > 0:
                        prof[hr] += w * duty * frac / 1000
    # wrap hours past midnight of the last day to the first day
    prof[:24] += prof[days * 24:]
    return prof[:days * 24].reshape(days, 24)


if __name__ == '__main__':
    import pandas as pd
    rows = []
    for k in LISTS:
        p = build(k)
        rows.append(dict(firm=k, kwh_day=p.sum(1).mean(), kwh_day_p5=np.percentile(p.sum(1), 5), kwh_day_p95=np.percentile(p.sum(1), 95),
                         peak_kw=p.max(), load_factor=p.mean() / p.max(), night_share=p[:, list(range(0, 7)) + [21, 22, 23]].sum() / p.sum()))
    print(pd.DataFrame(rows).round(3).to_string())
