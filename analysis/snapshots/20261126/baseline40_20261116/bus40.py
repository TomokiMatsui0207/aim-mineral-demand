"""Conditional bus completion. No observed global-average or full 32-element BOM claim."""
from pathlib import Path
import json,re,sys,hashlib,importlib.util,copy
import numpy as np,pandas as pd
P=Path('/workspace/bus32_completion_20261111')
spec=importlib.util.spec_from_file_location('accounts32','/workspace/baseline40_20261116/accounts40.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
M=s.M;K=len(M);J=s.J;Y=s.Y;N=len(Y)
procs=json.loads((P/'processes.json').read_text())
def canon(x):return re.sub('[^a-z0-9]','',x.lower())
SRC=json.loads(Path('/workspace/bus_size_library_20261111/source_manifest.json').read_text())
CASES=[dict(name='B1_regional_proxy_Al_substitution',alloy='Al_proxy',size='regional',india=.65,brass='Cu70Zn30'),dict(name='B2_literal_AlLi_and_leaded_brass',alloy='AlLi2pct',size='regional',india=.70,brass='Cu615Zn355Pb3'),dict(name='B3_all_standard_size',alloy='Al_proxy',size='standard',india=.65,brass='Cu70Zn30')]
AUD=[];UNRES=[];COEFF=[];PROFILES=[];RULES=[]
AW={'Li':6.94,'Ni':58.6934,'Mn':54.938044,'Co':58.933194,'O':15.999,'P':30.973762,'F':18.998403163,'Al':26.9815385,'Si':28.085,'Zn':65.38,'C':12.011,'H':1.008,'Fe':55.845,'Ti':47.867,'N':14.007}
def vec(d):return np.array([d.get(m,0.) for m in M],float)
def formula(d):
 mol=sum(AW[k]*v for k,v in d.items());return vec({k:AW[k]*v/mol for k,v in d.items() if k in J})
def mix(f):
 assert sum(f.values())<=1+1e-10
 return vec(f)
# Coarse source-grade interpretation, not an assay of the vehicle.
STEEL={'Fe':.9786,'Mn':.015,'Si':.005} # remainder C/P/S and unreported impurities outside assigned32
STAIN={'Fe':.74,'Cr':.18,'Ni':.08}
CAST={'Fe':.955,'Si':.02,'Mn':.005}
# Italian bus motor disclosed-material proxy plus separately reported steel.
MOTOR={'Al':42.3,'Cu':11.6*.7,'Zn':11.6*.3+.0134,'Ni':.0402,'Fe':62.1+.898*.74+3.85*.68,'Cr':.898*.18,'Nd':3.85*.30,'Dy':3.85*.01,'B':3.85*.01}
MOTOR['Ni']+=.898*.08
MOTOR={k:v/sum(MOTOR.values()) for k,v in MOTOR.items()} # known-material normalization is an explicit surrogate
_modules=pd.read_csv('/workspace/mineral2100/output/vehicle_completion_v4/component_inventory.csv')
_module=_modules[_modules['case'].eq('HEV4_sedan_teardown')&_modules.scope.eq('vehicle.power_electronics.MG2_power_module')]
MODULE60=vec(_module.set_index('mineral').quantified_kg_per_vehicle.dropna().to_dict())
MODULE_CFG=json.loads(Path('/workspace/HEV_grid_quantification_20261104/input/hev_refinement_v3/reference.json').read_text())
def inverter_module(power):
 if power<=0:return np.zeros(K),0.,0
 count=int(np.ceil(power/200.));unit_power=max(power/count,20.)
 assert 20<=unit_power<=200
 materials={m:count*(base+slope*(unit_power-20))/1000 for m,(base,slope) in MODULE_CFG['power_module_materials_base_g_and_slope_g_per_kW'].items()}
 values={m:materials[m] for m in ['Cu','Ni','Zn']};values['Si']=materials['doped_Si']
 values['Al']=materials['Al2O3']*(2*AW['Al'])/(2*AW['Al']+3*AW['O'])
 for m,f in MODULE_CFG['solder_mass_fractions'].items():values[m]=values.get(m,0)+materials['solder']*f
 # Steel, glass and silicone portions are additional explicit composition proxies.
 values['Fe']=materials['Steel']*.9786
 values['Si']+=materials['Glass_fiber']*.6*AW['Si']/(AW['Si']+2*AW['O'])
 values['Si']+=(materials['Silicone_gel']+materials['Silicone_adhesive'])*AW['Si']/(AW['Si']+15.999+2*12.011+6*1.008)
 out=vec(values);mass=sum(materials.values());assert out.sum()<=mass+1e-10
 return out,mass,count
# Explicit process/service exclusions: services may also use kg units.
SERV=['metal working','sheet rolling','impact extrusion','extrusion, plastic','injection moulding','thermoforming','casting,','welding,','laminating service','electricity','heat,','natural gas','assembly operation','maintenance','charger, level','factory','facility','occupation,','transport,']
NON=['water','acid','hydroxide','nitrogen','argon','acetylene','lubricating','ethylene glycol','isopropanol','potassium carbonate','carbon dioxide','phenolic resin','polyethylene','polypropylene','polycarbonate','polyurethane','polyphenylene','nylon','synthetic rubber','acrylonitrile','graphite','carbon black','carbon fiber','nafion','polytetrafluoro','tetrafluoroethylene','polyamide','battery separator','anode, graphite']
def primitive(name,c):
 n=name.lower()
 if any(x in n for x in SERV):return np.zeros(K),'service_excluded'
 if n.startswith(('anode, graphite','graphite')):return mix({'C':1.}),'graphite_element_proxy'
 if n.startswith('platinum'):return mix({'Pt':1.}),'platinum_element_input'
 if n.startswith('titanium dioxide'):return formula({'Ti':1,'O':2}),'titanium_dioxide_stoichiometry'
 if n.startswith('magnesium'):return mix({'Mg':1.}),'magnesium_metal_proxy'
 if n.startswith('lithium hexafluorophosphate'):return formula({'Li':1,'P':1,'F':6}),'electrolyte_salt_stoichiometry'
 if n.startswith('battery module packaging'):return mix({'Al':.5}),'packaging_Al50pct_polymer50pct_proxy'
 if n.startswith(('tap water','sulfur dioxide','sodium hydroxide','sulfuric acid','nitric acid','hydrochloric acid','potassium hydroxide','ethylene carbonate','dimethyl carbonate')):return np.zeros(K),'process_auxiliary_or_selected_formula_no32'
 if n.startswith('aluminium alloy, alli'):
  return mix({'Al':.98,'Li':.02} if c['alloy']=='AlLi2pct' else {'Al':1.}),'explicit_alloy_sensitivity'
 if n.startswith('steel, chromium steel 18/8'):return mix(STAIN),'source_18_8_coarse_grade'
 if n.startswith(('steel, low-alloyed','reinforcing steel')):return mix(STEEL),'steel_assumed_minor_elements'
 if n.startswith('cast iron'):return mix(CAST),'cast_iron_proxy'
 if n.startswith('brass '):return mix({'Cu':.615,'Zn':.355,'Pb':.03} if c['brass']!='Cu70Zn30' else {'Cu':.7,'Zn':.3}),'grade_proxy_C260_or_C360'
 if n.startswith('soft solder, sn97cu3'):return mix({'Sn':.97,'Cu':.03}),'source_grade_formula'
 if n.startswith('aluminium oxide'):return formula({'Al':2,'O':3}),'stoichiometry'
 if n.startswith(('aluminium,','aluminium collector')):return mix({'Al':1.}),'aluminium_grade_unspecified_proxy'
 if n.startswith('copper'):return mix({'Cu':1.}),'element_input'
 if n.startswith('silicone product'):return formula({'Si':1,'O':1,'C':2,'H':6}),'PDMS_repeat_unit_proxy'
 if n.startswith(('glass fibre','ceramic tile')):return formula({'Si':1,'O':2})*.6,'silica_fraction_60pct_proxy'
 for element,symbol in [('nickel','Ni'),('tin ','Sn'),('zinc','Zn'),('silicon ','Si'),('lead','Pb'),('silver','Ag')]:
  if n.startswith(element):return mix({symbol:1.}),'element_input'
 if n.startswith(('platinum','gold','titanium dioxide')):return np.zeros(K),'out_of_32'
 if any(n.startswith(x) for x in NON):return np.zeros(K),'no_assigned32_in_selected_formula'
 if n.startswith('cathode, nmc-'):
  chem=re.search('nmc-(111|622|811)',n)[1];z={'111':(1/3,1/3,1/3),'622':(.6,.2,.2),'811':(.8,.1,.1)}[chem]
  return formula({'Li':1,'Ni':z[0],'Mn':z[1],'Co':z[2],'O':2}),'cathode_stoichiometry'
 if n.startswith('cathode, lfp'):return formula({'Li':1,'Fe':1,'P':1,'O':4}),'cathode_stoichiometry'
 return None,'unresolved'
# Resolve a generic electronic unit using the existing bus/lorry electronics material-input recipe.
def electronics(c):
 rows=next(v[1] for k,v in procs.items() if v[0].lower().startswith('power electronics, for lorry'))
 out=np.zeros(K)
 for n,u,q in rows:
  v,why=primitive(n,c)
  if u=='kg' and v is not None and why!='service_excluded':out+=q*v
 assert out.sum()<=1.0001
 return out

def walk(name,unit,q,c,root,owner,depth=0):
 if depth>18:raise ValueError('cycle')
 v,kind=primitive(name,c)
 if kind=='service_excluded' or unit not in ['kg','kilogram']:
  AUD.append((c['name'],root,owner,name,unit,q,kind));return np.zeros(K)
 if v is not None:
  AUD.append((c['name'],root,owner,name,unit,q,kind));return q*v
 n=name.lower()
 # Mechanical masses are converted using donor components only if no source recipe exists.
 if n.startswith('electric motor,'):
  AUD.append((c['name'],root,owner,name,unit,q,'Italian_bus_known_material_normalized_motor_proxy'));return q*vec(MOTOR)
 if n.startswith('inverter, for electric passenger'):
  power=max((q-4.1)/.053,0.)
  module,module_mass,module_count=inverter_module(power)
  # Known module replaces part of the casing proxy, rather than being added twice.
  assert module_mass<=q+1e-10
  remaining=max(q-module_mass,0.)
  AUD.append((c['name'],root,owner,name,unit,q,f'Nordelof_Eq1_{module_count}_parallel_modules_each20to200kW_plus_Al90Cu10_casing_proxy'))
  return module+remaining*mix({'Al':.9,'Cu':.1})
 if any(t in n for t in ['converter, for electric passenger','inverter, for electric passenger','power distribution unit,','management system,','electronic component,','electronics, for control','transformer, high voltage']):
  AUD.append((c['name'],root,owner,name,unit,q,'bus_electronics_recipe_transfer_proxy'));return q*electronics(c)
 if n.startswith('fuel tank {'):
  AUD.append((c['name'],root,owner,name,unit,q,'fuel_tank_steel90pct_proxy'));return q*.9*vec(STEEL)
 if n.startswith('fuel tank, compressed hydrogen'):
  AUD.append((c['name'],root,owner,name,unit,q,'composite_tank_Al10pct_Fe5pct_proxy'));return q*mix({'Al':.1,'Fe':.05})
 # Alias default cell to NMC622 explicitly. This does not establish actual bus chemistry shares.
 key=canon(name)
 if n.startswith('battery cell {'):key=next(k for k,v in procs.items() if v[0].lower().startswith('battery cell, nmc-622'))
 if key in procs:
  out=np.zeros(K)
  for sub,u,val in procs[key][1]:out+=walk(sub,u,q*val,c,root,owner,depth+1)
  return out
 UNRES.append((c['name'],root,owner,name,unit,q,'unquantified_increment_not_proven_zero'))
 return np.zeros(K)

def library(c):
 d=pd.read_csv('/workspace/bus_size_library_20261111/assembly_inputs_42.csv');out={}
 for name,g in d.groupby('vehicle_process'):
  if 'overnight charging' in name:pt='BEV'
  elif 'fuel cell electric' in name:pt='FCV'
  elif 'diesel hybrid' in name:pt='HEV'
  elif name.startswith('Bus, diesel,'):pt='ICE'
  else:continue
  body=np.zeros(K);pack=np.zeros(K);pmass=0.
  for r in g.itertuples():
   if r.input.lower().startswith('glider lightweighting'):
    # Source signed substitutions: +0.8kg aluminium, -3.57kg steel per kg lightweighting activity.
    body+=r.amount_per_vehicle*(.8*mix({'Al':.98,'Li':.02} if c['alloy']=='AlLi2pct' else {'Al':1.})-3.57*mix(STEEL));continue
   if r.role!='部品入力・材料構成への展開対象':continue
   owner='traction_battery' if r.input.lower().startswith(('battery cell','battery bop')) else 'nonbattery'
   v=walk(r.input,r.unit,r.amount_per_vehicle,c,name,owner)
   if owner=='traction_battery':pack+=v;pmass+=r.amount_per_vehicle
   else:body+=v
  # Auxiliary battery absent from generic assembly recipe: explicit prior 12V donor initial battery only.
  body[J['Pb']]+=21.8 if pt!='ICE' else 43.5
  # DOE May2023 draft candidate, not a verified July-final intensity or observed adoption share.
  if pt in ['BEV','FCV']:
   ga=.006 if c['name'].startswith('B2') else .003
   body[J['Ga']]+=ga;body[J['Fe']]-=ga
  assert body.min()>=-1e-6 and pack.min()>=-1e-6
  out[g['size'].iloc[0],pt]=(body,pack)
  for i,m in enumerate(M):
   COEFF.append(dict(case=c['name'],size=g['size'].iloc[0],powertrain=pt,mineral=m,body_kg=body[i],traction_pack_kg=pack[i],total_kg=body[i]+pack[i],status='conditional_quantified_subtotal' if body[i]+pack[i]>1e-12 else 'unreported_increment_not_proven_zero'))
 assert len(out)==24
 return out

EU={'XE15','XE10','XE3','XEWI','XEEI','XENI'}
def profile(region,pt,c):
 # Every region receives an explicit computational proxy, never an invented observation.
 if c['size']=='standard':return {'13m-city':1.},'all_standard_counterfactual'
 base={'9m':.136,'13m-city':.694,'13m-city-double':.05,'18m':.12}
 basis='UITP2019_selected_operator_stock_transferred_to_sales; not_country_or_powertrain_observation'
 if region=='CHN':
  if pt=='BEV':return {'9m':.49,'13m-city':.51},'CATARC2019_BEV_chart_rounded; all_under10m_mapped9m'
  if pt=='FCV':return {'13m-city':1.},'12m_FCV_demonstration_vehicle_proxy; no_sales_share_observed'
  return {'9m':344225/448191,'13m-city':(56847+47119)/448191},'CAAM2020_allpower_wholesale_including_incomplete_chassis_transferred_to_ICE_HEV'
 if region=='IND':
  if pt=='BEV':return {'9m':c['india'],'13m-city':1-c['india']},'C40_2020_operating_or_tender_proxy; remaining_assigned_standard'
  if pt=='FCV':return {'13m-city':1.},'standard_FCV_proxy_no_observed_size_mix'
  return {'9m':45814/(45814+40016),'13m-city':40016/(45814+40016)},'SIAM_FY2019_20_LCV_MHCV_passenger_proxy; unresolved_version_difference'
 if region=='JPN':return {'9m':6221/9334,'13m-city':3113/9334},'JAMA2020_allpower_small_large_transferred; small_mapped9m_not_measured_length'
 if region=='BRA':return {'9m':3609/16319,'13m-city':8409/16319,'13m-coach':(3102+1199)/16319},'FABUS2020_new_chassis_body_production_proxy_not_domestic_registration; excludes_nonmember_Volare'
 if region in EU and pt=='ICE':
  q={k:v*.52 for k,v in base.items()};q['13m-coach']=.48;return q,'EU2019_12mplus_city_coach_split_combined_UITP_urban_mix; size_scope_transfer'
 return base,basis

def annual_counts(sc):
 d=pd.read_csv(f'/workspace/mineral2100/input/updated_2611091342/native/updated_native_drivers_{sc}.csv');d=d[d.technology.str.startswith('TPBSOI_')]
 rows=[]
 for r in d.itertuples():
  pt=r.technology.split('_')[-1];pt='ICE' if pt in ['EXT','NEW','HEF1'] else pt
  for y in range(max(2020,int(r.year-r.model_time_interval+1)),min(2100,int(r.year))+1):rows.append((r.region,pt,y,(r.new_rate_native+r.replacement_rate_native)*1e6))
 z=pd.DataFrame(rows,columns=['region','powertrain','year','count']).groupby(['region','powertrain','year'],as_index=False)['count'].sum()
 chk=z.groupby(['year','powertrain'])['count'].sum();old=s.acts[s.acts.Sc.eq(sc)&s.acts.vehicle_class.eq('BUS')].set_index(['year','powertrain']).new_vehicles_year
 np.testing.assert_allclose(chk.reindex(old.index),old,rtol=1e-10,atol=1e-6)
 return z

# Same retirement accounting as the established S1. New assemblies replace old ones, rather than add a second bus.
def cohorts(counts,vectors,c):
 gross=np.zeros((N,K));retired=np.zeros_like(gross);extra=np.zeros_like(gross);stock=np.zeros(K)
 for (region,pt),g in counts.groupby(['region','powertrain']):
  nums=g.set_index('year')['count'];body,batt=vectors(region,pt)
  for vintage in range(2005,2101):
   n=float(nums.get(max(vintage,2020),0))*(.5 if vintage<2020 else 1.)
   if n==0:continue
   death=vintage+15
   if vintage>=2020:gross[vintage-2020]+=n*body/1000
   if vintage<2020<=death:stock+=n*body/1000
   if 2020<=death<=2100:retired[death-2020]+=n*body/1000
   if not batt.any():continue
   for t in range(vintage,death,8):
    if 2020<=t<=2100:
     gross[t-2020]+=n*batt/1000
     if t>vintage:extra[t-2020]+=n*batt/1000
    end=min(t+8,death)
    if t<2020<=end:stock+=n*batt/1000
    if 2020<=end<=2100:retired[end-2020]+=n*batt/1000
 return gross,retired,extra,stock


