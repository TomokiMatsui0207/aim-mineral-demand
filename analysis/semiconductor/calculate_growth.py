"""Ga7% replacement of residual allocation; Si2% held as prior case.
Gross demand only; independent case, never overwrite original results.
"""
from pathlib import Path
import argparse
import pandas as pd,numpy as np,json,hashlib
from openpyxl.styles import Font,PatternFill,Alignment
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input-dir',type=Path,required=True,help='Private directory containing annual40.csv.gz and sectors40.csv.gz')
parser.add_argument('--output-dir',type=Path,required=True)
args=parser.parse_args()
I=args.input_dir;O=args.output_dir;O.mkdir(parents=True,exist_ok=True)
a=pd.read_csv(I/'annual40.csv.gz');s=pd.read_csv(I/'sectors40.csv.gz');rows=[];annual=[]
for sc in ['Baseline','300C']:
 for m,g in [('Ga',.06),('Ga',.07),('Si',.02)]:
  z=s[(s.Scenario==sc)&(s.Mineral==m)].sort_values('Year');b=a[(a.Scenario==sc)&(a.Mineral==m)].sort_values('Year');y=z.Year.to_numpy();other=z.Other_t.to_numpy();gross=b.Product_t.to_numpy()
  np.testing.assert_array_equal(y,b.Year.to_numpy());assert len(y)==81
  initial=.5*other[0] if m=='Ga' else 12407e6*.0254**2*.000775*2330/1000
  oldsemi=initial*other/other[0];remaining=other-oldsemi
  sem=initial*(1+g)**np.minimum(y-2020,30)
  total=gross-oldsemi+sem
  assert np.all(remaining>=-1e-6)
  np.testing.assert_allclose(total,z[['Power_t','Storage_t','Vehicles_t','Grid_t','Hydrogen_t']].sum(axis=1).to_numpy()+remaining+sem,rtol=1e-12)
  assert np.isclose(total[0],gross[0]);np.testing.assert_allclose(sem[y>=2050],sem[y==2050][0])
  # Existing Ga and Si recycled-material use is zero; this case does not rebuild scrap cohorts.
  assert np.allclose(b.Secondary_t,0)
  for j,yr in enumerate(y):annual.append(dict(Scenario=sc,Mineral=m,Rate_pct=round(g*100,6),Year=int(yr),Semiconductor_t=sem[j],Remaining_other_t=remaining[j],Original_semiconductor_proxy_t=oldsemi[j],Original_gross_t=gross[j],Revised_gross_t=total[j],Change_t=sem[j]-oldsemi[j]))
  for end in [2050,2100]:
   ix=y<=end;v=sem[ix].sum();den=total[ix].sum()
   rows.append(dict(Scenario=sc,Mineral=m,Rate_pct=round(g*100,6),End=end,Initial2020_t=initial,Semiconductor_at_end_t_yr=sem[y==end][0],Semiconductor_cumulative_t=v,Original_total_t=gross[ix].sum(),Revised_total_t=den,Share_pct=100*v/den,Change_from_original_t=(sem-oldsemi)[ix].sum()))
R=pd.DataFrame(rows);AN=pd.DataFrame(annual)
main=R[(R.Mineral.eq('Ga')&R.Rate_pct.eq(7))|(R.Mineral.eq('Si')&R.Rate_pct.eq(2))].copy()
g=R[R.Mineral.eq('Ga')]
comp=g.pivot(index=['Scenario','End'],columns='Rate_pct',values=['Semiconductor_cumulative_t','Revised_total_t','Share_pct']);comp.columns=[f'{x}_Ga{y:g}' for x,y in comp.columns];comp=comp.reset_index()
comp['Semiconductor_increase_pct']=100*(comp.Semiconductor_cumulative_t_Ga7/comp.Semiconductor_cumulative_t_Ga6-1)
comp['Total_increase_pct']=100*(comp.Revised_total_t_Ga7/comp.Revised_total_t_Ga6-1)
N=pd.DataFrame([
['設定','Ga：2020～2050年に年7%（1.07倍）、2051年以降は2050年の年間需要を維持。Si：年2%の設定を維持。'],
['Ga基準年','2020年その他部門の50%＝384.4735tを半導体へ配分。観測された世界半導体用途割合ではなく独自仮定。'],
['Si基準年','2020年ウェハー出荷面積12407百万平方インチ×代表厚さ775μm×密度2330kg/m3＝14454.1261t。'],
['二重計上防止','元のその他部門から、基準年半導体相当量×元のその他部門成長倍率を差し引き、新しい半導体経路に置換。半導体全量を元総需要へ単純加算しない。'],
['割合の分母','変更後の全部門累積需要。半導体を含む同じ元素の累積需要が分母。'],
['会計','リサイクル控除前の鉱物需要。元データのGa/Siの再生材使用量がゼロであることは確認したが、リサイクル・寿命の統合モデル全体を再実行したものではない。'],
['7%の根拠','Han et al.(2024), 世界全用途の一次Ga消費量101t(2000)→432t(2021)、年平均7.17%を丸めて半導体向けへ転用。半導体固有の実績・将来予測ではない。'],
['出典','Han et al.(2024), Tracking two decades of global gallium stocks and flows: A dynamic material flow analysis. DOI:10.1016/j.resconrec.2023.107391'],
['期間の仮定','成長率を2050年まで適用し、その後一定とする延長条件は独自仮定。'],
['他用途','GaAs/GaN、LED、パワー半導体別の内訳は推計していない。基準年50%配分と成長率転用の影響は残る。'],
['元結果','AIM_lifetime_results_20261216の6部門結果を使用。元ファイルは変更せず別ケースとして保存。'],
['前ケースとの比較','同じ基準年・残余配分・期間設定でGa成長率だけ6%→7%を変更。Siは同一。']
],columns=['項目','説明'])
for name,d in [('main',main),('comparison_Ga6_Ga7',comp),('annual',AN),('all_cases',R),('conditions',N)]:d.to_csv(O/(name+'.csv'),index=False,encoding='utf-8-sig')
with pd.ExcelWriter(O/'Semiconductor_Ga7_results.xlsx',engine='openpyxl') as w:
 for name,d in [('設定と根拠',N),('年7%結果',main),('年6%との比較',comp),('年次需要',AN),('全計算結果',R)]:d.to_excel(w,sheet_name=name,index=False)
 for sh in w.book:
  sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
  for c in sh[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='345469')
  for col in sh.columns:sh.column_dimensions[col[0].column_letter].width=27
  for row in sh:
   for c in row:c.alignment=Alignment(vertical='top',wrap_text=True)
  if sh.title=='設定と根拠':
   sh.column_dimensions['B'].width=105
   for i in range(2,sh.max_row+1):sh.row_dimensions[i].height=48
(O/'README_ja.txt').write_text('\n\n'.join(x+': '+y for x,y in N.values),encoding='utf-8')
(O/'verification.json').write_text(json.dumps({'nonnegative_residual':True,'unchanged2020_gross':True,'plateau_after2050':True,'sector_balance_verified':True,'existing_Ga_Si_secondary_use_zero':True,'original_files_not_modified':True,'input_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in I.iterdir()}},indent=2))
print(main.to_string(index=False));print(comp.to_string(index=False))
