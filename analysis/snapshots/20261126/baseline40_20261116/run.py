"""One adopted 40-element baseline; proxy values are recorded, not claimed as observations."""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np
P=Path(__file__).parent;sys.path.insert(0,str(P));import bus40 as b
s=b.s;M=s.M;Y=s.Y;K=s.K;N=s.N;c=b.CASES[0]
print('Building 40-element regional bus inventory',flush=True)
lib=b.library(c);annual=[];sectors=[];base=[];salesout=[];intensity=[]
for sc in ['Baseline','300C']:
 print('Calculating',sc,flush=True)
 counts=b.annual_counts(sc);regions=sorted(counts.region.unique());vectors={}
 for r in regions:
  for pt in ['ICE','HEV','BEV','FCV']:
   shares,basis=b.profile(r,pt,c);assert np.isclose(sum(shares.values()),1.)
   vectors[r,pt]=(sum(v*lib[z,pt][0] for z,v in shares.items()),sum(v*lib[z,pt][1] for z,v in shares.items()))
   for z,v in shares.items():salesout.append((sc,r,pt,z,v,basis))
 whole,bodies=s.vehicle_vectors(s.BASE);vg,vr,extras=s.vehicle_flows(sc,s.BASE);vstock=s._VEHICLE_INITIAL_STOCK[s.BASE['name'],sc]
 ob=b.cohorts(counts,lambda r,pt:(bodies['BUS',pt][0],s.pack('BUS',pt,2020,s.BASE)),s.BASE)
 nb=b.cohorts(counts,lambda r,pt:vectors[r,pt],s.BASE)
 vehicle=vg-ob[0]+nb[0];rv=vr-ob[1]+nb[1];vstock=vstock-ob[3]+nb[3]
 assert vehicle.min()>-1e-5
 sec,ret,stock=s.nonvehicle(sc,s.BASE);sec['vehicles']=vehicle;ret+=rv;explicit=sum(sec.values())
 rate=s.RATES;h=.5;otherraw=(s.P0+rate[0]*ret[0]-explicit[0])/(1-rate[0]*h)
 draw=np.maximum(-otherraw*(1-rate[0]*h),0);other0=np.maximum(otherraw,0)
 factor=s.matrix(s.old[s.old.Sc.eq(sc)],'growth_factor');assert np.isfinite(factor).all()
 other=other0[None,:]*factor;ret+=s.delayed_retirement(other,20,h);sec['other']=other
 gross=sum(sec.values());stock+=vstock+20*h*other0;stocks=stock+np.cumsum(gross-ret,axis=0);assert stocks.min()>-1e-5
 recovered=ret*rate;bank=np.zeros(K);used=np.zeros_like(gross);banks=np.zeros_like(gross);initial=np.zeros_like(gross);initial[0]=draw
 for i in range(N):
  avail=bank+recovered[i];used[i]=np.minimum(np.maximum(gross[i]-initial[i],0),avail);bank=avail-used[i];banks[i]=bank
 primary=gross-used-initial;mine=primary/s.rr
 np.testing.assert_allclose(primary[0],s.P0,rtol=1e-10,atol=1e-6)
 np.testing.assert_allclose(gross,primary+used+initial,rtol=1e-12,atol=1e-5)
 np.testing.assert_allclose(banks,np.cumsum(recovered-used,axis=0),rtol=1e-10,atol=1e-5)
 assert np.isfinite(mine).all() and primary.min()>-1e-5
 for i,y in enumerate(Y):
  for k,m in enumerate(M):
   annual.append((sc,int(y),m,gross[i,k],used[i,k],primary[i,k],mine[i,k],recovered[i,k],banks[i,k],initial[i,k]))
   sectors.append((sc,int(y),m,*[sec[z][i,k] for z in ['power','stationary_battery','vehicles','grid','hydrogen','other']]))
 for k,m in enumerate(M):base.append((sc,m,s.P0[k],explicit[0,k],otherraw[k],other0[k],draw[k],primary[0,k]-s.P0[k]))
 for cls in ['LDV','TRUCK_SMALL','TRUCK_LARGE']:
  for pt in ['ICE','HEV','PHV','BEV','FCV']:
   for k,m in enumerate(M):intensity.append((sc,cls,pt,2020,m,whole[cls,pt][0,k]))
a=pd.DataFrame(annual,columns=['Scenario','Year','Mineral','Product_t','Secondary_t','Primary_t','Mine_element_t','Recovered_t','Secondary_stock_t','Initial_draw_t'])
z=pd.DataFrame(sectors,columns=['Scenario','Year','Mineral','Power_t','Storage_t','Vehicles_t','Grid_t','Hydrogen_t','Other_t'])
np.testing.assert_allclose(z.iloc[:,3:].sum(axis=1),a.Product_t)
a.to_csv(P/'annual40.csv.gz',index=False);z.to_csv(P/'sectors40.csv.gz',index=False)
pd.DataFrame(base,columns=['Scenario','Mineral','Supply2020_t','Explicit2020_t','Other_raw2020_t','Other2020_t','Initial_draw2020_t','closure_t']).to_csv(P/'baseline_audit.csv',index=False)
pd.DataFrame(salesout,columns=['Scenario','Region','Powertrain','Bus_size','Share','Basis']).drop_duplicates().to_csv(P/'bus_profiles.csv',index=False)
pd.DataFrame(intensity,columns=['Scenario','Class','Powertrain','Year','Mineral','kg_vehicle']).to_csv(P/'vehicle_intensities2020.csv',index=False)
s.RATE_AUDIT.to_csv(P/'recycling_rates.csv',index=False)
co=[]
for end in [2050,2100]:
 x=a[a.Year.le(end)].merge(z,on=['Scenario','Year','Mineral'],validate='one_to_one').groupby(['Scenario','Mineral']).sum(numeric_only=True).drop(columns='Year').reset_index();x['Start']=2020;x['End']=end;co.append(x)
cu=pd.concat(co,ignore_index=True);cu.to_csv(P/'cumulative40.csv',index=False)
verification={'scenarios':2,'minerals':40,'years':81,'rows':len(a),'sectors':6,'single_baseline':True,'bus_regional_proxy':'B1','all_balances_checked':True,'observed_full_inventory':False,'initial_draw':pd.DataFrame(base)[6].sum(),'source_sha256':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P/'run.py',P/'accounts40.py',P/'bus40.py',Path('/workspace/mineral2100/output/extra8_scope/supply_scope_candidates.csv')]}}
(P/'verification.json').write_text(json.dumps(verification,indent=2))
print('DONE',len(a),'rows; inventory draw',verification['initial_draw'],flush=True)
