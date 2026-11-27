from pathlib import Path
import json,hashlib
import pandas as pd,numpy as np
P=Path(__file__).parent;W=Path('/workspace');S=W/'Sc_C_revision_20261125';Y=np.arange(2020,2101)
a=pd.read_csv(S/'annual40_revised.csv.gz');sec=pd.read_csv(S/'sectors40_revised.csv.gz');oldrates=pd.read_csv(W/'baseline40_20261116/recycling_rates.csv').set_index('mineral')
book=next((W/'mineral2100/originals').glob('Pelotte*/Data/EV_MI_MS_Recycling.xlsx'))
evo=pd.read_excel(book,sheet_name='Recycling_Evolution',index_col=0)
names={'Co':'Cobalt','Cu':'Copper','Dy':'Dysprosium','Li':'Lithium','Nd':'Neodymium','Ni':'Nickel','Pr':'Praesodymium'}
new={m:0. for m in oldrates.index}
for rate,ms in [(80,'Fe'),(70,'Pb'),(65,'Pt'),(55,'Al Mn'),(50,'Cr Nb Zn'),(40,'Ag Mg'),(30,'Mo'),(25,'Ir'),(20,'W'),(15,'Sn Cd'),(10,'Ti')]:
 for m in ms.split():new[m]=rate/100
for m in names:new[m]=None
assert len(new)==40
rateaudit=[];annual=[];sectors=[];audits=[]
def old_rate(m):
 r=oldrates.loc[m];pts={2020:float(r.rate2020),2050:float(r.rate2050)}
 if m in names:
  e=evo[(evo.index==names[m])&evo.SSPs.eq('SSP2')];assert len(e)==1
  for y in [2028,2032,2050]:pts[y]=float(e.iloc[0][y if y in e.columns else str(y)])
 return np.interp(Y,sorted(pts),[pts[y] for y in sorted(pts)])
def retirement_other(flow):return np.r_[np.repeat(.5*flow[0],20),flow[:-20]]
for m in oldrates.index:
 ro=old_rate(m);rn=ro.copy() if m in names else np.repeat(new[m],len(Y))
 for y,o,n in zip(Y,ro,rn):rateaudit.append((m,int(y),o,n,'Pene_SSP2_unchanged' if m in names else 'Ti10_V0_reference_proxy_selected' if m in ['Ti','V'] else 'rounded_review_working_assumption'))
 for sc in ['Baseline','300C']:
  z=a[(a.Mineral==m)&(a.Scenario==sc)].sort_values('Year');v=sec[(sec.Mineral==m)&(sec.Scenario==sc)].sort_values('Year').copy();assert len(z)==81 and len(v)==81
  oth=v.Other_t.to_numpy();explicit=v[['Power_t','Storage_t','Vehicles_t','Grid_t','Hydrogen_t']].sum(axis=1).to_numpy();P0=z.Primary_t.iloc[0]
  # Recover the archived non-other retirement stream from its recycling account.
  # Sc had zero recycling and remains zero; its unavailable retirement does not affect this recalculation.
  ret_exp=np.divide(z.Recovered_t.to_numpy(),ro,out=np.zeros(len(Y)),where=ro>0)-retirement_other(oth)
  if m=='Sc':ret_exp=np.zeros(len(Y))
  assert ret_exp.min()>-1e-5,(m,sc,ret_exp.min());ret_exp=np.maximum(ret_exp,0)
  assert oth[0]>0,(sc,m,'zero baseline other requires archived growth factors')
  factor=oth/oth[0]
  def run(rates):
   raw0=(P0+rates[0]*ret_exp[0]-explicit[0])/(1-.5*rates[0]);other0=max(0.,raw0)
   initial=np.zeros(len(Y));initial[0]=max(0.,-raw0*(1-.5*rates[0]))
   other=other0*factor;gross=explicit+other;rec=(ret_exp+retirement_other(other))*rates
   bank=0.;uses=[];banks=[]
   for i in range(len(Y)):
    use=min(max(gross[i]-initial[i],0),bank+rec[i]);bank+=rec[i]-use;uses.append(use);banks.append(bank)
   use=np.array(uses);primary=gross-use-initial
   np.testing.assert_allclose(primary[0],P0,rtol=1e-10,atol=1e-6)
   np.testing.assert_allclose(gross,primary+use+initial,atol=1e-6)
   np.testing.assert_allclose(banks,np.cumsum(rec-use),atol=1e-5)
   assert primary.min()>-1e-6 and min(banks)>-1e-6
   return other,gross,rec,use,primary,np.array(banks),initial
  back=run(ro)
  np.testing.assert_allclose(back[4],z.Primary_t.to_numpy(),rtol=1e-10,atol=1e-5)
  other,gross,rec,use,primary,banks,initial=run(rn)
  mult=np.divide(z.Mine_element_t.to_numpy(),z.Primary_t.to_numpy(),out=np.ones(len(Y)),where=z.Primary_t.to_numpy()>0)
  v['Other_t']=other;sectors.append(v)
  for i,y in enumerate(Y):annual.append((sc,int(y),m,gross[i],use[i],primary[i],primary[i]*mult[i],rec[i],banks[i],initial[i]))
  audits.append((sc,m,P0,oth[0],other[0],initial[0],float(np.max(np.abs(back[4]-z.Primary_t.to_numpy())))))
out=pd.DataFrame(annual,columns=a.columns);ss=pd.concat(sectors,ignore_index=True)
out.to_csv(P/'annual40.csv.gz',index=False);ss.to_csv(P/'sectors40.csv.gz',index=False)
rr=pd.DataFrame(rateaudit,columns=['Mineral','Year','Old_rate','New_rate','Status']);rr.to_csv(P/'recycling_rates_annual.csv',index=False)
pd.DataFrame(audits,columns=['Scenario','Mineral','Supply2020_t','Old_other2020_t','New_other2020_t','Initial_draw2020_t','Backtest_max_error_t']).to_csv(P/'baseline_recalibration.csv',index=False)
cs=[]
for end in [2050,2100]:
 q=out[out.Year.le(end)].merge(ss,on=['Scenario','Year','Mineral']).groupby(['Scenario','Mineral']).sum(numeric_only=True).drop(columns='Year').reset_index();q['Start']=2020;q['End']=end;cs.append(q)
cu=pd.concat(cs,ignore_index=True);cu.to_csv(P/'cumulative40.csv',index=False)
previous=pd.read_csv(W/'Sc_C_graphs_final_20261125/comparison40_data.csv')
replace=[c for c in cu if c not in ['Scenario','Mineral','Start','End']]
d=previous.drop(columns=replace).merge(cu,on=['Scenario','Mineral','Start','End'],validate='one_to_one')
for basis,prefix in [('Primary_t','Primary'),('Mine_element_t','Mine')]:
 for ref in ['Reserve','Resource']:d[f'{prefix}_to_{ref}_reference_ratio']=d[basis]/d[f'{ref}_reference_t']
d['Revision']='rounded_recycling_Ti10_V0_20261126';d.to_csv(P/'comparison40_data.csv',index=False)
diff=cu.merge(previous[['Scenario','Mineral','Start','End','Primary_t']],on=['Scenario','Mineral','Start','End'],suffixes=('','_old'))
diff['Change_t']=diff.Primary_t-diff.Primary_t_old;diff['Change_percent']=100*diff.Change_t/diff.Primary_t_old.replace(0,np.nan)
diff.to_csv(P/'change_vs_previous.csv',index=False)
summary=diff.groupby(['Scenario','End'])[['Primary_t_old','Primary_t']].sum();summary['Change_percent']=100*(summary.Primary_t/summary.Primary_t_old-1);summary.to_csv(P/'total_change.csv');print(summary.to_string())
notes=pd.DataFrame([['Ti/V','Ti10%（BGS用途加重10.3%の丸め代理）、V0%（UNEP<1%の回収信用なし近似）。世界実測確定値ではない。'],['Rates','7鉱物はPene SSP2系列を維持。他33は丸め案。'],['Scope','その他基準年需要を再校正。明示5部門の製造需要・原単位・AIM活動量は変更しない。'],['Initial draw','負の基準年残余があればその他0・初期引当を分離。Initial_draw_tを参照。'],['Backtest','旧率で旧結果を全80系列再現してから新率を適用。Scは旧新とも0のため廃棄量復元不要。'],['Resources','既存の条件付き参照を継承。Cは物質範囲不一致で比率を非表示、Sc埋蔵量は欠損。'],['Graphs','リサイクル後のPrimary_tを比較。損失換算後のMine_element_tは別列。'],['Time','2020–2050/2100の各年を両端含めて合算。']],columns=['Item','Notes'])
with pd.ExcelWriter(P/'results_rounded_recycling.xlsx',engine='openpyxl') as w:
 for name,f in [('Cumulative40',cu),('Comparison',d),('Change',diff),('Rates',rr[rr.Year.isin([2020,2050,2100])]),('Calibration',pd.DataFrame(audits,columns=['Scenario','Mineral','Supply2020_t','Old_other2020_t','New_other2020_t','Initial_draw2020_t','Backtest_max_error_t'])),('Notes',notes)]:
  f.to_excel(w,sheet_name=name,index=False);w.sheets[name].freeze_panes='C2'
verification={'annual_rows':len(out),'cumulative_rows':len(cu),'minerals':out.Mineral.nunique(),'old_rate_backtest_passed':True,'baseline_primary_supply_preserved':True,'material_balance_passed':True,'recycling_bank_balance_passed':True,'Ti_V_selected':{'Ti':.1,'V':0.},'initial_draw2020_total_t':float(out.Initial_draw_t.sum()),'sources_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [S/'annual40_revised.csv.gz',S/'sectors40_revised.csv.gz',P/'recalculate.py']}}
(P/'verification.json').write_text(json.dumps(verification,indent=2))
