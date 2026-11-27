from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np
P=Path(__file__).parent;BASE=Path('/workspace/baseline40_20261116')
sys.path.insert(0,str(BASE));import bus40 as b
s=b.s;k=s.J['C'];N=s.N
# Graphite slot excludes Na-ion hard carbon; retain other elemental inventories.
original_pack=s._compute_pack
changes=[]
def corrected_pack(cls,pt,year,c):
 v=original_pack(cls,pt,year,c).copy()
 if cls=='LDV' and pt in ['BEV','PHV']:
  w=s.cs[s.cs.year.eq(min(2100,max(2020,int(year))))]
  share=float(w.loc[w.Battery_type.str.startswith('Gr-'),'share'].sum())
  old=v[k];v[k]*=share
  changes.append((cls,pt,year,old,v[k],old-v[k],'Na-ion hard-carbon proxy separated from graphite; total carbon is not asserted absent'))
 return v
s._compute_pack=corrected_pack;s._PACK_CACHE.clear();s._VECTOR_CACHE.clear()
primitive=b.primitive
excluded=[]
def graphite_only(name,c):
 v,why=primitive(name,c)
 if v is not None and v[k]>0 and not name.lower().startswith(('graphite','anode, graphite')):
  excluded.append((name,why,float(v[k])));v=v.copy();v[k]=0.
 return v,why
b.primitive=graphite_only
print('Rebuilding corrected inventories',flush=True)
lib=b.library(b.CASES[0]);ann=[];sect=[];route_rows=[];split_audit=[]
for scenario in ['Baseline','300C']:
 print(scenario,flush=True)
 counts=b.annual_counts(scenario);vectors={}
 for region in sorted(counts.region.unique()):
  for pt in ['ICE','HEV','BEV','FCV']:
   shares,_=b.profile(region,pt,b.CASES[0]);vectors[region,pt]=(sum(w*lib[z,pt][0] for z,w in shares.items()),sum(w*lib[z,pt][1] for z,w in shares.items()))
 whole,bodies=s.vehicle_vectors(s.BASE);vg,vr,_=s.vehicle_flows(scenario,s.BASE)
 ob=b.cohorts(counts,lambda region,pt:(bodies['BUS',pt][0],s.pack('BUS',pt,2020,s.BASE)),s.BASE)
 nb=b.cohorts(counts,lambda region,pt:vectors[region,pt],s.BASE)
 vehicle=vg-ob[0]+nb[0];vret=vr-ob[1]+nb[1]
 sec,ret,_=s.nonvehicle(scenario,s.BASE);sec['vehicles']=vehicle;ret+=vret
 explicit=sum(sec.values());rate=s.RATES;h=.5
 other0=(s.P0+rate[0]*ret[0]-explicit[0])/(1-rate[0]*h)
 assert other0.min()>=0
 factor=s.matrix(s.old[s.old.Sc.eq(scenario)],'growth_factor')
 sec['other']=other0[None,:]*factor;ret+=s.delayed_retirement(sec['other'],20,h)
 gross=sum(sec.values());rec=ret*rate;bank=np.zeros(s.K);used=np.zeros_like(gross);banks=np.zeros_like(gross)
 for i in range(N):
  avail=bank+rec[i];used[i]=np.minimum(gross[i],avail);bank=avail-used[i];banks[i]=bank
 primary=gross-used;mine=primary/s.rr
 np.testing.assert_allclose(primary[0],s.P0,rtol=1e-10,atol=1e-6)
 np.testing.assert_allclose(gross,primary+used,rtol=1e-12,atol=1e-5)
 for i,year in enumerate(s.Y):
  for j,m in enumerate(s.M):
   ann.append((scenario,int(year),m,gross[i,j],used[i,j],primary[i,j],mine[i,j],rec[i,j],banks[i,j],0.))
   sect.append((scenario,int(year),m,*[sec[z][i,j] for z in ['power','stationary_battery','vehicles','grid','hydrogen','other']]))
 # Routes: explicitly a literature-transfer case, not observed global shares.
 # All vehicle C after cleaning is assigned to battery-grade proxy; truck carbon ambiguity remains.
 batt=vehicle[:,k]+sec['stationary_battery'][:,k]
 batt_ret=vret[:,k]+s.delayed_retirement(sec['stationary_battery'],10,h)[:,k]
 nonbattery=sec['power'][:,k]+sec['grid'][:,k]+sec['hydrogen'][:,k]
 nonbattery_ret=s.delayed_retirement(sec['power'],30,h)[:,k]+s.delayed_retirement(sec['grid'],40,h)[:,k]+s.delayed_retirement(sec['hydrogen'],20,h)[:,k]
 assert np.isclose(s.P0[k],2560000.)
 route_gross=[];route_primary=[]
 for route,share,pool in [('natural',.30,1100000.),('synthetic',.70,1460000.)]:
  # Existing 2020 proxy supply pools retained; no invented world observations.
  extra=nonbattery if route=='synthetic' else np.zeros(N)
  extra_ret=nonbattery_ret if route=='synthetic' else np.zeros(N)
  e=batt*share+extra;d=batt_ret*share+extra_ret
  o0=(pool+.2*d[0]-e[0])/(1-.2*h);assert o0>=0
  o=o0*factor[:,k];g=e+o;rr=(d+s.delayed_retirement(o[:,None],20,h)[:,0])*.2
  rb=0.;rs=[];ru=[];rp=[]
  for i in range(N):
   use=min(g[i],rb+rr[i]);rb=rb+rr[i]-use;rs.append(rb);ru.append(use);rp.append(g[i]-use)
  rp=np.array(rp);np.testing.assert_allclose(rp[0],pool,rtol=1e-12)
  bs=np.divide(batt*share,g,out=np.zeros(N),where=g>0)
  # Allocate utilized recycling proportionately across uses, not a second subtraction.
  battery_primary=rp*bs;other_primary=rp-battery_primary
  for i,year in enumerate(s.Y):
   route_rows.append((scenario,int(year),route,share,float(pool),g[i],ru[i],rp[i],rs[i],o[i],battery_primary[i],other_primary[i],battery_primary[i]/(.37 if route=='natural' else .36),
    'deposit-contained graphite' if route=='natural' else 'raw coke',
    battery_primary[i]/.37+other_primary[i] if route=='natural' else np.nan))
  route_gross.append(g);route_primary.append(rp)
  split_audit.append((scenario,route,pool,e[0],o0,rp[0]-pool))
 np.testing.assert_allclose(sum(route_gross),gross[:,k],rtol=1e-10,atol=1e-6)
 np.testing.assert_allclose(sum(route_primary),primary[:,k],rtol=1e-10,atol=1e-6)
a=pd.DataFrame(ann,columns=['Scenario','Year','Mineral','Product_t','Secondary_t','Primary_t','Mine_element_t','Recovered_t','Secondary_stock_t','Initial_draw_t'])
z=pd.DataFrame(sect,columns=['Scenario','Year','Mineral','Power_t','Storage_t','Vehicles_t','Grid_t','Hydrogen_t','Other_t'])
a.to_csv(P/'annual40_revised.csv.gz',index=False);z.to_csv(P/'sectors40_revised.csv.gz',index=False)
cumulative=[]
for end in [2050,2100]:
 q=a[a.Year.le(end)].merge(z,on=['Scenario','Year','Mineral']).groupby(['Scenario','Mineral']).sum(numeric_only=True).drop(columns='Year').reset_index();q['Start']=2020;q['End']=end;cumulative.append(q)
cu=pd.concat(cumulative,ignore_index=True);cu.to_csv(P/'cumulative40_revised.csv',index=False)
old=pd.read_csv(BASE/'cumulative40.csv');diff=cu.merge(old,on=['Scenario','Mineral','Start','End'],suffixes=('_new','_old'))
for col in ['Product_t','Primary_t','Vehicles_t','Other_t']:
 diff[col+'_change']=diff[col+'_new']-diff[col+'_old']
 diff[col+'_change_percent']=100*diff[col+'_change']/diff[col+'_old'].replace(0,np.nan)
for col in ['Product_t','Primary_t','Mine_element_t']:
 np.testing.assert_allclose(diff.loc[diff.Mineral.ne('C'),col+'_new'],diff.loc[diff.Mineral.ne('C'),col+'_old'],rtol=1e-12,atol=1e-6)
diff[diff.Mineral.eq('C')].to_csv(P/'C_old_new_comparison.csv',index=False)
routes=pd.DataFrame(route_rows,columns=['Scenario','Year','Route','Natural_or_synthetic_fraction_in_battery_proxy','Supply2020_product_equivalent_proxy_t','Product_t','Secondary_used_t','Primary_product_t','Bank_t','Other_product_t','Battery_primary_product_t','Nonbattery_primary_product_t','Battery_feedstock_required_t','Feedstock_basis','Natural_feedstock_total_t'])
routes.to_csv(P/'C_routes_annual.csv',index=False)
rc=[]
for end in [2050,2100]:
 q=routes[routes.Year.le(end)].groupby(['Scenario','Route']).sum(numeric_only=True).drop(columns=['Year','Natural_or_synthetic_fraction_in_battery_proxy','Supply2020_product_equivalent_proxy_t']).reset_index();q['End']=end;q['Start']=2020;rc.append(q)
rc=pd.concat(rc,ignore_index=True);rc.to_csv(P/'C_routes_cumulative.csv',index=False)
pd.DataFrame(changes,columns=['Class','Powertrain','Year','Old_C_kg','Graphite_kg','Non_graphite_carbon_proxy_kg','Rule']).drop_duplicates().to_csv(P/'LDV_carbon_reclassification.csv',index=False)
pd.DataFrame(excluded,columns=['Component','Rule','Excluded_C_kg_per_kg']).drop_duplicates().to_csv(P/'Bus_non_graphite_carbon_removed.csv',index=False)
pd.DataFrame(split_audit,columns=['Scenario','Route','Supply2020_proxy_t','Explicit2020_t','Other2020_t','Closure_error_t']).to_csv(P/'C_route_baseline_audit.csv',index=False)
# Preserve official/world distinction. Supply total is not manufactured from an Australian value.
sc=cu[cu.Mineral.eq('Sc')][['Scenario','Start','End','Primary_t']].copy();sc['World_Reserves_t']=np.nan;sc['Official_World_Resources_t']=np.nan;sc['Literature_extractable_reference_t']=676000.;sc['Demand_over_literature_reference']=sc.Primary_t/676000.;sc.to_csv(P/'Sc_comparison.csv',index=False)
refs=pd.read_csv(BASE/'reserves_resources40.csv');refs.loc[refs.Mineral.eq('Sc'),'Reserve_reference_t']=np.nan;refs.loc[refs.Mineral.eq('Sc'),'Reserve_class']='World_total_not_quantified';refs.loc[refs.Mineral.eq('Sc'),'Reserve_source']='USGS MCS2026 Scandium';refs.loc[refs.Mineral.eq('Sc'),'Resource_reference_t']=676000.;refs.loc[refs.Mineral.eq('Sc'),'Resource_reported_t']=np.nan;refs.loc[refs.Mineral.eq('Sc'),'Resource_class']='conditional_world_potentially_extractable_literature_NOT_official_resources';refs.loc[refs.Mineral.eq('Sc'),'Resource_source']='https://doi.org/10.1007/s41247-024-00118-y';refs.loc[refs.Mineral.eq('Sc'),'Scope_note']='676,000 t potentially extractable with assumed present technology/access, not formal Reserves; Australia-only 6,180 t kept in research source table, not World point.';refs.to_csv(P/'reference_options_revised.csv',index=False)
verification=dict(old_files_untouched=True,annual_rows=len(a),minerals=40,scenarios=2,other39_unchanged=True,annual_balances=True,natural_synthetic_2020_closure=True,natural_synthetic_sum_to_corrected_graphite=True,baseline_sha256=hashlib.sha256((BASE/'cumulative40.csv').read_bytes()).hexdigest(),status='working transfer case; processing feedstocks supplemental, not a final geological adequacy judgement')
(P/'verification.json').write_text(json.dumps(verification,indent=2));print(diff[diff.Mineral.eq('C')][['Scenario','End','Primary_t_old','Primary_t_new','Primary_t_change_percent']].to_string(index=False),flush=True);print('DONE',flush=True)
