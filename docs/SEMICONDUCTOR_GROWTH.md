# Semiconductor growth sensitivity: Ga and Si

This update contains two reproducible screening cases. It does not replace the
six-sector baseline or rerun the full retirement/recycling model.

## Run

From the repository root (Python, pandas, numpy and openpyxl required):

```sh
python analysis/semiconductor/calculate_growth.py --input-dir /path/to/private/inputs --output-dir results/semiconductor_growth
python analysis/semiconductor/calculate_intensity.py --annual results/semiconductor_growth/annual.csv --output-dir results/semiconductor_intensity
```

Private inputs are `annual40.csv.gz` and `sectors40.csv.gz`, from the AIM lifetime
revision used in the analysis. Annual columns: Scenario, Year, Mineral,
Product_t, Secondary_t. Sector columns: Scenario, Year, Mineral, Power_t,
Storage_t, Vehicles_t, Grid_t, Hydrogen_t, Other_t. Each scenario/mineral must
have one row per year, 2020–2100. Both Baseline and 300C are required.

## Settings and boundaries

- Ga: 50% of 2020 Other demand is allocated to a semiconductor proxy. This is
  an assumption, not an observed global semiconductor share.
- Si: 2020 wafer area 12,407 million square inches, thickness 775 micrometres,
  density 2,330 kg/m3; initial proxy 14,454.1261 tonnes. This measures wafer
  silicon content, not gross manufacturing feedstock including process losses.
- Ga growth: 7%/year; Si: 2%/year, through 2050. The first script also retains
  the previous Ga 6% comparison. Activity is held constant after 2050.
- The old semiconductor proxy follows Other growth and is removed before
  inserting the independent pathway. Remaining Other and explicit sectors stay
  unchanged. Shares use revised gross all-sector demand as denominator.
- The second script applies an additional intensity decline: 8.6870699% per
  decade in 2020–2030, 8.4250954% in 2030–2040, and 8.7272405% in 2040–2100.
  Annual multiplier is `(1 + decadal_change)**0.1`; decline continues after 2050.
- These are the archived common intensity factors labelled OECD (2019) in the
  Penelope input, not a verified semiconductor-specific forecast.
- Ga 7% is transferred from all-use primary consumption growth, 101 t in 2000
  to 432 t in 2021 (7.17% CAGR). It may already reflect intensity changes.
  Adding an intensity decline is therefore a separate assumption case and may
  double-count technical improvement; it is not a uniquely corrected forecast.
- Source: Han et al., *Tracking two decades of global gallium stocks and flows:
  A dynamic material flow analysis*, DOI: 10.1016/j.resconrec.2023.107391.
- Si 2% is a rounded historical wafer-area growth proxy, not a forecast to 2100.
- Inputs and generated model results remain private/ignored. Original files
  are never overwritten. Outputs compare cumulative 2020–2050 and 2020–2100,
  including both endpoints. The scripts verify unchanged 2020 total demand
  and replacement balance. Existing Ga/Si recycled-material use is checked as zero.

## Other-economy growth audit

Archived Other demand uses each year's GDP_PPP ratio multiplied by the common
intensity factor. Baseline and 300C have identical normalized growth factors.
Period-average GDP growth: 3.4001%, 2.6174%, 2.2197%, 1.6362% per year for
2020–2030, 2030–2040, 2040–2050, 2050–2100 respectively. Corresponding Other
demand growth: 2.4646%, 1.7182%, 1.2905%, 0.7123%. These are compound period
averages, not constant annual model inputs. The 2100/2020 Other factor is 2.452148.

These public scripts are the latest semiconductor extension only. Their presence
does not establish that every intermediate local thesis calculation is published.
