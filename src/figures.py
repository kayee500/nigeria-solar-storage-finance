"""Figures for the manuscript (vector PDF and 600 dpi PNG)."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
C = {'shop': '#257de0', 'clinic': '#f47230', 'supermarket': '#00b894'}
LAB = {'shop': 'Small shop', 'clinic': 'Clinic', 'supermarket': 'Supermarket'}
MK = {'shop': 'o', 'clinic': 's', 'supermarket': '^'}
INK, INK2, GRID = '#1f1f1f', '#5c5c5c', '#e3e3e3'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
                     'legend.frameon': False, 'lines.linewidth': 2})
def save(fig, name):
    fig.savefig(f'figures/{name}.pdf', bbox_inches='tight'); fig.savefig(f'figures/{name}.png', dpi=600, bbox_inches='tight')
    plt.close(fig)

# ---- Figure 1: exchange rate and dollar price of fuel
fx = pd.read_csv('data/processed/fx_monthly.csv', parse_dates=['Date']).set_index('Date')['ngn_per_usd']
fu = pd.read_csv('data/processed/fuel_monthly.csv', parse_dates=['date']).set_index('date')
fx = fx['2016-01':]; fu = fu['2016-01':]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8))
ax[0].plot(fx.index, fx.values, color=INK, lw=1.8)
ax[0].set_title('(a) Official exchange rate', loc='left', fontsize=9, color=INK)
ax[0].set_ylabel('Naira per US dollar')
cols = {'diesel_lagos': ('Lagos', C['shop'], 'o'), 'diesel_kano': ('Kano', C['clinic'], 's'), 'diesel_rivers': ('Rivers (Port Harcourt)', C['supermarket'], '^')}
fxa = fx.reindex(fu.index, method='nearest')
for k, (lab, col, m) in cols.items():
    s = (fu[k] / fxa).dropna()
    ax[1].plot(s.index, s.values, color=col, lw=1.4, label=lab, marker=m, markevery=12, ms=4)
ax[1].set_title('(b) Diesel pump price in US dollars', loc='left', fontsize=9, color=INK)
ax[1].set_ylabel('US dollars per litre')
ax[1].axvline(pd.Timestamp('2023-06-01'), color=INK2, lw=0.8, ls='--')
ax[1].text(pd.Timestamp('2023-04-01'), 2.45, 'Exchange rate\nunified (2023)', fontsize=7, color=INK2, va='top', ha='right')
ax[1].legend(loc='upper left', fontsize=7.5)
fig.tight_layout(); save(fig, 'Figure_1')

# ---- Figure 2: value under the two appraisal methods
d = pd.read_csv('results/nine_cases.csv')
fig, ax = plt.subplots(figsize=(7.2, 3.2))
y = np.arange(len(d))[::-1]; h = 0.36
ax.barh(y + h / 2, d.npv_usd_benchmark_ngn / 1e6, h, color='#b6d5f8', edgecolor='white', lw=1, label='US-dollar method (8% dollar discount rate, no currency risk)')
ax.barh(y - h / 2, d.npv_det_cash / 1e6, h, color='#2370cd', edgecolor='white', lw=1, label='Naira method (29.4% naira cost of equity, expected depreciation)')
for yi, a, b in zip(y, d.npv_usd_benchmark_ngn / 1e6, d.npv_det_cash / 1e6):
    ax.text(a + 1, yi + h / 2, f'{a:.1f}', va='center', fontsize=7, color=INK2)
    ax.text(b + 1, yi - h / 2, f'{b:.1f}  ({a / b:.1f}x)', va='center', fontsize=7, color=INK)
ax.set_yticks(y); ax.set_yticklabels(d.firm); ax.grid(axis='y', visible=False)
ax.set_xlabel('Net present value of switching, million naira (cash purchase)')
ax.legend(loc='lower center', bbox_to_anchor=(0.45, 1.0), fontsize=7.5, ncol=1)
ax.set_xlim(0, 100)
fig.tight_layout(); save(fig, 'Figure_2')

# ---- Figure 3: chance of a loss by financing route
routes = [('cash', 'Cash purchase'), ('naira_loan', 'Naira bank loan'), ('pto_naira', 'Pay-to-own, naira fee'),
          ('usd_loan', 'US dollar loan'), ('pto_usd', 'Pay-to-own, dollar-linked fee')]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
rng = np.random.default_rng(3)
for i, (r, lab) in enumerate(routes):
    yy = len(routes) - 1 - i
    for fk in C:
        v = d.loc[d.firm_key == fk, f'mc_{r}_prob_loss'] * 100
        ax.scatter(v, yy + rng.uniform(-0.12, 0.12, len(v)), s=26, color=C[fk], marker=MK[fk], edgecolor='white', lw=0.8,
                   label=LAB[fk] if i == 0 else None, zorder=3)
    m = d[f'mc_{r}_prob_loss'].mean() * 100
    ax.plot([m, m], [yy - 0.3, yy + 0.3], color=INK, lw=1.6, zorder=4)
    ax.text(max(m, 0) + 0.4, yy + 0.3, f'mean {m:.1f}%', fontsize=7, color=INK, va='bottom')
ax.set_yticks(range(len(routes))); ax.set_yticklabels([l for _, l in routes][::-1]); ax.grid(axis='y', visible=False)
ax.set_xlabel('Chance that switching loses money (share of 10,000 simulated paths, %)')
ax.set_xlim(-0.5, max(16, d[[f'mc_{r}_prob_loss' for r, _ in routes]].max().max() * 100 + 1))
ax.legend(loc='lower right', fontsize=7.5, ncol=3)
fig.tight_layout(); save(fig, 'Figure_3')

# ---- Figure 4: grid quality
g = pd.read_csv('results/grid_curve_lagos.csv')
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9))
for fk in C:
    s = g[g.firm_key == fk]
    ax[0].plot(s.grid_hours, s.npv_cash / 1e6, color=C[fk], marker=MK[fk], ms=4.5, label=LAB[fk])
    ax[1].plot(s.grid_hours, s.ploss_cash * 100, color=C[fk], marker=MK[fk], ms=4.5, label=LAB[fk])
ax[0].axhline(0, color=INK2, lw=0.8)
for a in ax:
    a.axvline(16, color=INK2, lw=0.8, ls='--'); a.set_xlabel('Hours of grid supply per day')
    a.set_xticks(range(4, 23, 2))
ax[0].text(16.3, 78, 'Base case\n(16 hours)', fontsize=7, color=INK2, va='top')
ax[0].set_ylabel('NPV, million naira (cash)'); ax[0].set_title('(a) Value of switching', loc='left', fontsize=9)
ax[1].set_ylabel('Chance of a loss (%)'); ax[1].set_title('(b) Chance of a loss, cash purchase', loc='left', fontsize=9)
ax[1].legend(loc='upper left', fontsize=7.5)
fig.tight_layout(); save(fig, 'Figure_4')
print('ok')
