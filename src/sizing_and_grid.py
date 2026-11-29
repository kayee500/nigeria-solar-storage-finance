import sys; sys.path.insert(0,'src')
import pandas as pd, cases as C, run_case as rc
rows=[]
pk={'10 kVA package':dict(pv_kw=4.8,batt_kwh=15,inv_kva=10,package_ngn=7_000_000*1.075,inv_price_ngn=1_150_000),
    '12 kVA package':dict(pv_kw=4.8,batt_kwh=15,inv_kva=12,package_ngn=7_500_000*1.075,inv_price_ngn=1_400_000),
    '24 kVA package':dict(pv_kw=14.4,batt_kwh=30,inv_kva=24,package_ngn=14_000_000*1.075,inv_price_ngn=2_800_000)}
for name,t in pk.items():
    for c in C.CITIES:
        f,tech=C.make('clinic',c,tech=t); s,_,_=rc.run(f,tech,label=name)
        sg=rc.typical_year.cache[(id(f),id(tech),True)]
        rows.append(dict(test='sizing',case=f.name,variant=name,gen_hours_solar=sg['gen_h'],gen_hours_gen=s['gen_h_G'],payback=s['simple_payback_y'],irr=s['project_irr_ngn'],npv=s['npv_det_cash'],ploss=s['mc_cash_prob_loss']))
for fk in C.FIRMS:
    for c in C.CITIES:
        for gh in (12,16,20):
            f,tech=C.make(fk,c,firm=dict(grid_hours=gh)); s,_,_=rc.run(f,tech,label=f'grid {gh}h')
            rows.append(dict(test='grid',case=f.name,variant=f'{gh} hours',gen_hours_solar=None,gen_hours_gen=s['gen_h_G'],payback=s['simple_payback_y'],irr=s['project_irr_ngn'],npv=s['npv_det_cash'],ploss=s['mc_cash_prob_loss']))
d=pd.DataFrame(rows); d.to_csv('results/sizing_and_grid.csv',index=False)
pd.set_option('display.width',200); print(d.round(3).to_string())
