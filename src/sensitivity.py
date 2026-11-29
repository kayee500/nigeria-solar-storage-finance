import sys, json, copy
sys.path.insert(0,'src')
import numpy as np, pandas as pd
from model import *
import run_case as rc

def go(label, firm=None, tech=None, fin=None, **kw):
    firm = firm or Firm(); tech = tech or Tech(); fin = fin or Finance()
    s,res,e = rc.run(firm, tech, fin, label=label, **kw)
    return s

rows=[]
rows.append(go('Base case'))
rows.append(go('Fuel at latest price (May 2026 spike)', fuel_start='latest'))
rows.append(go('Generator 37% more fuel-efficient (diesel curve)', tech=Tech(petrol_factor=1.0)))
rows.append(go('Generator upkeep 100 naira per hour', tech=Tech(gen_om_ngn_h=100)))
rows.append(go('Generator lasts 8,000 hours', tech=Tech(gen_life_h=8000)))
rows.append(go('Solar package 25% dearer', tech=Tech(package_ngn=Tech().package_ngn*1.25)))
rows.append(go('Battery replaced in year 7', tech=Tech(batt_repl_year=7)))
rows.append(go('Fuel follows exchange rate only halfway', passthrough=0.5))
rows.append(go('Grid tariff frozen in naira', grid_index=False))
rows.append(go('Crisis-level currency volatility (31%)', fx_vol=0.308))
rows.append(go('Better grid: 20 hours a day', firm=Firm(grid_hours=20)))
rows.append(go('Band A grid: 20 hours at 209.50 naira', firm=Firm(grid_hours=20, tariff_ngn=209.5)))
rows.append(go('Worse grid: 12 hours a day', firm=Firm(grid_hours=12)))
df=pd.DataFrame(rows)
df.to_csv('results/lagos_shop_sensitivity.csv',index=False)
cols=['label','gen_h_G','fuel_l_G','gen_cost_y1','solar_cost_y1','simple_payback_y','project_irr_ngn','npv_det_cash','mc_cash_prob_loss','mc_naira_loan_prob_loss','mc_usd_loan_prob_loss','mc_cash_p5']
pd.set_option('display.width',250)
print(df[cols].round(3).to_string())
