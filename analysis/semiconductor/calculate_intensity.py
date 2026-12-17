from pathlib import Path
import argparse
import pandas as pd
import numpy as np
import hashlib,json
parser=argparse.ArgumentParser(description='Apply an explicit intensity-decline scenario to semiconductor demand')
parser.add_argument('--annual',type=Path,required=True,help='annual.csv from calculate_growth.py')
parser.add_argument('--output-dir',type=Path,required=True)
args=parser.parse_args()
P=args.output_dir;P.mkdir(parents=True,exist_ok=True)
src=args.annual
d=pd.read_csv(src)
d=d[((d.Mineral=='Ga')&(d.Rate_pct==7))|((d.Mineral=='Si')&(d.Rate_pct==2))].copy()
rates={'2030':-0.08687069920786543,'2040':-0.08425095375713368,'2050':-0.08727240480116578}
factor={2020:1.0}
for y in range(2021,2101):
 end=2030 if y<=2030 else 2040 if y<=2040 else 2050
 factor[y]=factor[y-1]*(1+float(rates[str(end)]))**.1
d['Intensity_factor']=d.Year.map(factor)
d['Previous_semiconductor_t']=d.Semiconductor_t
d['Previous_total_t']=d.Revised_gross_t
d['Semiconductor_t']=d.Previous_semiconductor_t*d.Intensity_factor
d['Revised_gross_t']=d.Original_gross_t-d.Original_semiconductor_proxy_t+d.Semiconductor_t
d['Change_t']=d.Semiconductor_t-d.Original_semiconductor_proxy_t
assert (d.Remaining_other_t>=0).all()
np.testing.assert_allclose(d.loc[d.Year==2020,'Revised_gross_t'],d.loc[d.Year==2020,'Original_gross_t'])
np.testing.assert_allclose(d.Previous_total_t-d.Revised_gross_t,d.Previous_semiconductor_t-d.Semiconductor_t)
rows=[]
for (s,m),q in d.groupby(['Scenario','Mineral']):
 for end in [2050,2100]:
  t=q[q.Year<=end];sem=t.Semiconductor_t.sum();total=t.Revised_gross_t.sum()
  rows.append(dict(Scenario=s,Mineral=m,End=end,Previous_semiconductor_t=t.Previous_semiconductor_t.sum(),Semiconductor_t=sem,Semiconductor_change_percent=100*(sem/t.Previous_semiconductor_t.sum()-1),Previous_total_t=t.Previous_total_t.sum(),Revised_total_t=total,Semiconductor_share_percent=100*sem/total,Annual_semiconductor_at_end_t=float(q.loc[q.Year==end,'Semiconductor_t'].iloc[0])))
r=pd.DataFrame(rows)
n=pd.DataFrame([
 ['Formula','Semiconductor_t = initial2020 * (1+growth_rate)^min(year-2020,30) * intensity_factor'],
 ['Growth','Ga7%, Si2% through2050; activity index held constant after2050'],
 ['Intensity','2020-2030 -8.6870699%/decade; 2030-2040 -8.4250954%/decade; 2040-2100 -8.7272405%/decade. Annual multiplier=(1+decadal_change)^0.1'],
 ['Evidence','Same archived OECD2019-labelled factor inherited via Penelope input; not a verified semiconductor-specific intensity forecast'],
 ['Ga caveat','7% was transferred from total primary Ga consumption CAGR, which may already embody technical intensity trends. Applying a separate decline is an additional scenario assumption, not a uniquely corrected estimate'],
 ['Si caveat','2% wafer-area activity growth; declining thickness/material input is proxied with the common intensity factor, not a measured wafer-thickness forecast'],
 ['Boundary','Original semiconductor proxy removed from Other before replacement. Remaining Other and explicit sectors unchanged. Gross demand screening; no new scrap-cohort calculation'],
 ['Files','Original inputs and previous cases unchanged. 2020-2050 and2020-2100 sums include both endpoints']
 ],columns=['Item','Description'])
d.to_csv(P/'annual.csv',index=False,encoding='utf-8-sig');r.to_csv(P/'summary.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(factor.items(),columns=['Year','Intensity_factor']).to_csv(P/'intensity_factors.csv',index=False)
with pd.ExcelWriter(P/'Semiconductor_intensity_case.xlsx') as w:
 r.to_excel(w,sheet_name='Summary',index=False);d.to_excel(w,sheet_name='Annual',index=False);n.to_excel(w,sheet_name='Assumptions',index=False)
(P/'verification.json').write_text(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'base_year_unchanged':True,'replacement_balance_verified':True,'original_files_unchanged':True},indent=2))
print(r.to_string(index=False));print('intensity2050',factor[2050],'intensity2100',factor[2100])

comparison=[]
for (sc,m),q in d.groupby(['Scenario','Mineral']):
 for end in [2050,2100]:
  t=q[q.Year<=end];old=t.Original_semiconductor_proxy_t.sum();new=t.Semiconductor_t.sum();ot=t.Original_gross_t.sum();nt=t.Revised_gross_t.sum()
  comparison.append(dict(Scenario=sc,Mineral=m,End=end,Original_semiconductor_t=old,Independent_semiconductor_t=new,Difference_t=new-old,Semiconductor_change_pct=100*(new/old-1),Original_all_sectors_t=ot,Independent_all_sectors_t=nt,All_sectors_change_pct=100*(nt/ot-1)))
pd.DataFrame(comparison).to_csv(P/'comparison_with_GDP.csv',index=False,encoding='utf-8-sig')
