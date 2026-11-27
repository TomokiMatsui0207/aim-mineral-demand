from pathlib import Path
import pandas as pd,numpy as np,json,hashlib
from openpyxl.styles import Font,Alignment,PatternFill
P=Path(__file__).parent
r=pd.read_csv(P/'C_routes_cumulative.csv');r.loc[r.Route.eq('synthetic'),'Natural_feedstock_total_t']=np.nan;r.to_csv(P/'C_routes_cumulative.csv',index=False)
new=pd.read_csv(P/'cumulative40_revised.csv');old=pd.read_csv('/workspace/baseline40_20261116/cumulative40.csv');c=new[new.Mineral.eq('C')].merge(old[old.Mineral.eq('C')],on=['Scenario','Mineral','Start','End'],suffixes=('_new','_old'))
short=c[['Scenario','End','Primary_t_old','Primary_t_new']].copy();short.columns=['Scenario','End','Old_graphite_demand_t','Revised_graphite_demand_t'];short['Change_percent']=(short.Revised_graphite_demand_t/short.Old_graphite_demand_t-1)*100
assumptions=pd.DataFrame([
('Definition of C','Graphite, not all carbon','Na-ion and silicone carbon are excluded from graphite; removal does not claim zero material demand.'),
('LDV graphite intensity','Prior 1 kg/kWh retained for Gr-* technologies','Na-ion portion removed from graphite. No change to battery capacity, other metals or chemistry shares.'),
('Na-ion hard carbon','Classified separately, no new measured intensity adopted','Old 1 kg/kWh carbon contribution is recorded as a reclassification proxy, not a validated hard-carbon inventory.'),
('Truck graphite','Prior ANL combined graphite/carbon pool retained as graphite proxy','Still may include conductive carbon; documented unresolved proxy, not assayed graphite-only composition.'),
('Bus graphite','Only material explicitly called graphite assigned to graphite C','Silicone C excluded; does not remove Si or other elements.'),
('Battery natural fraction','0.30','Gorman et al.2025 US 2025–2040 transfer; fixed for this World 2020–2100 case, not observed global future.'),
('Battery synthetic fraction','0.70','Paired with natural 0.30.'),
('Power graphite route','100% synthetic working assumption','Small unclassified power graphite row assigned to synthetic; source route not confirmed.'),
('Base natural supply','1,100,000 t/year','Old USGS2021-derived 2020 pool held as product-equivalent proxy; not processing-adjusted observed product supply.'),
('Base synthetic supply','1,460,000 t/year','Old 2018 synthetic output held to 2020; not newly confirmed 2020 observation.'),
('Other-sector natural/synthetic','Calibrated separately from each base supply pool','Old growth factor preserved. Not observed end-use composition.'),
('Graphite recycling rate','0.20 of retiring graphite, constant','Prior analyst assumption, not confirmed actual world recycling. Separate route banks; proportional allocation to uses.'),
('Natural processing yield for optional feedstock column','0.37','Gorman2025 section4.1.4 deposit-contained graphite to battery product; not raw-ore grade and not concentrate-to-product yield.'),
('Synthetic processing yield for optional feedstock column','0.36','Gorman2025 section4.2.2 raw coke to battery-grade product. Do not apply to already produced graphite supply.'),
('Processing before/after resource boundaries','Supplemental feedstock estimates only','USGS recoverable natural resources and literature deposit-contained yield are not fully harmonized. Avoid multiplying losses already included in recoverable definitions.'),
('Processing-fines coproducts','No credit to other-sector demand','Potential use of fines in industrial applications unmodeled; optional feedstock amount may be high-side.'),
('Sc world reserves','Missing / not quantified','Australian 6,180 t no longer plotted as world total.'),
('Sc working resource comparison','676,000 t literature potentially extractable amount','Sverdrup&Sverdrup2024; assumed present technology/access. Not official geological Resources or proved reserves.'),
('Other 39 elemental demand quantities','Numerically unchanged','All balances and unchanged-element comparisons asserted in recalculate.py.'),
('Status','Working revision with literature transfers','No statement that natural graphite is definitively sufficient/insufficient. Original outputs remain preserved.')],columns=['Item','Adopted_setting','Reason_or_limit'])
comp=pd.read_csv('/workspace/comparison40_20261116/comparison40_audit.csv')
for col in new.columns:
 if col in comp.columns and col not in ['Scenario','Mineral','Start','End']:
  vals=new.set_index(['Scenario','Mineral','End'])[col]
  comp[col]=[vals.loc[(x.Scenario,x.Mineral,x.End)] for x in comp.itertuples()]
mask=comp.Mineral.eq('Sc');comp.loc[mask,'Reserve_reference_t']=np.nan;comp.loc[mask,'Resource_reference_t']=676000.;comp.loc[mask,'Resource_reported_t']=np.nan;comp.loc[mask,'Resource_proxy']=True;comp.loc[mask,'Reserve_conditional']=True
for col in ['Reserve_ratio','Resource_ratio']:
 if col in comp.columns:comp.loc[mask,col]=np.nan
refnew=pd.read_csv(P/'reference_options_revised.csv').set_index('Mineral')
for col in ['Reserve_class','Reserve_source','Resource_class','Resource_source','Reserve_scope_conditional']:
 comp.loc[mask,col]=refnew.loc['Sc',col]
for amount,prefix in [('Primary_t','Primary'),('Mine_element_t','Mine')]:
 for resource,denom in [('Reserve','Reserve_reference_t'),('Resource','Resource_reference_t')]:
  col=f'{prefix}_to_{resource}_reference_ratio'
  comp[col]=comp[amount]/comp[denom]
  comp.loc[comp.Scope_mismatch,col]=np.nan
comp.loc[mask,'Interpretation']='Conditional literature potentially extractable Sc comparison, NOT official world Resources; world Reserves unavailable.'
comp['Revision']='Sc_C_working_20261125';comp.loc[mask,'Scope_note']='World reserves not quantified; resource marker = conditional literature potentially extractable amount 676,000 t (2024), not official Resources.'
comp.to_csv(P/'comparison40_working.csv',index=False)
readme='''Sc・C 暫定更新版（2026年11月25日）

1. 実装した変更
・Na-ion電池に割り当てていたCを黒鉛から除き、別分類へ記録。Gr-*技術は旧1 kg/kWhを維持。
・バス部品中のシリコーンのCを黒鉛から除外。他の元素は変更しない。
・全部門の収支・リサイクル・その他部門の残余を再計算。他の39元素は旧結果と一致。
・Scの世界埋蔵量は欠損へ戻す。豪州のみの6,180 tは世界値にしない。
・Scの比較候補は文献の潜在回収量676,000 t。正式な世界Resourcesとは呼ばない。

2. 天然・合成の分割ケース
・車両・定置用蓄電池に計上した黒鉛は天然30%／合成70%。Gorman et al.2025の米国設定を転用する独自仮定。
・発電側の少量Cは合成100%と仮置。天然・合成2020供給は既存の110万t／146万tの代理を保持。
・その他経済部門は、各ルートで供給＋リサイクル＝個別部門＋その他を満たすよう解く。両者で別にリサイクル材を繰り越し、二重使用を防ぐ。
・この分割は観測世界平均ではない。貨物車の黒鉛／導電材未分解枠等の仮定も残る。

3. 表の読み方
Primary_product_t = 利用できるリサイクル材を差し引いた黒鉛製品必要量。これが天然／合成ごとの製品量。
Battery_feedstock_required_t = 電池用の差引後製品量を文献歩留まりで換算した追加試算。
天然0.37は地中の含有黒鉛から製品まで。合成0.36は原料コークスから製品までであり、原料が違う。両者を足して天然埋蔵量と比較しない。
Natural_feedstock_total_tは非電池用途の追加歩留まりを1としている。USGSのrecoverable資源と歩留まりの工程境界、加工粉の別用途への利用、基準年供給との工程統一は未解決なので、正式な枯渇判定には使わない。

4. 出力
Sc_C_working_results.xlsx：修正差分・全部門40元素・Sc比較候補・天然合成分割・仮定・出典。
comparison40_working.csv：更新Rグラフ用。Cは合計黒鉛の需要点のみ、天然資源点は表示しない。Scは埋蔵量点なし、条件付き文献比較値だけ。
recalculate.py：元データから再計算。元のbaseline40フォルダーを上書きしない。

5. 残る課題
天然・合成の世界の将来配合、2018合成供給の据置、貨物電池の炭素材区分、硬質炭素の原単位、回収材の品質・加工粉利用、地質統計との工程境界。
本更新で40鉱物すべての世界埋蔵量・資源量が確定したわけではない。
'''
(P/'README_JA.txt').write_text(readme)
sources=pd.read_csv('/workspace/Sc_C_research_20261125/sources.csv')
# Primary section-specific values supersede abstract-level rough 35% summary.
with pd.ExcelWriter(P/'Sc_C_working_results.xlsx',engine='openpyxl') as w:
 frames={'Summary_C':short,'Cumulative40':new,'Sc_comparison':pd.read_csv(P/'Sc_comparison.csv'),'Graphite_routes':r,'Route_calibration':pd.read_csv(P/'C_route_baseline_audit.csv'),'Assumptions':assumptions,'Sources':sources,'LDV_C_reclassification':pd.read_csv(P/'LDV_carbon_reclassification.csv'),'Bus_C_excluded':pd.read_csv(P/'Bus_non_graphite_carbon_removed.csv')}
 for name,frame in frames.items():
  frame.to_excel(w,sheet_name=name,index=False);ws=w.sheets[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
  for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(58,max(15,len(str(col[0].value))+2))
  for row in ws.iter_rows():
   for cell in row:
    cell.alignment=Alignment(wrap_text=True,vertical='top')
    if cell.row==1:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='183C59')
   if row[0].row>1 and name in ['Assumptions','Sources']:ws.row_dimensions[row[0].row].height=75
# Public plotting script is a portable standalone R file, input file can be picked in console.
scr=Path('/workspace/R_graphs40_english/plot_comparison40.R').read_text();scr=scr.replace('comparison40_data.csv','comparison40_working.csv');(P/'plot_comparison40_working.R').write_text(scr)
print(short.to_string(index=False))
