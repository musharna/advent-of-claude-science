# Dryad floral-reflectance inventory (dryad_load.py)

| set | spectra | full 300-700 | species | part labels (count) |
|---|---|---|---|---|
| LeCroy | 512 | 512 | 55 | 'n/a' 206, 'ray flower ligule' 25, 'petal base' 21, 'disc flower' 21, 'petal apex' 20, 'upper petal' 18, +38 more |
| Shrestha2016 | 152 | 152 | 136 | 'flower' 150, 'pollen' 2 |
| KempEllis | 160 | 160 | 62 | 'Upper petal surfaces' 80, 'Lower petal surfaces' 80 |
| Coetzee | 103 | 103 | 62 | 'corolla' 103 |
| Dalrymple2014 | 100 | 100 | 7 | 'flower' 100 |
| Ohashi | 10245 | 10245 | 219 | '' 3159, 'o' 1953, 'c' 1771, 's' 337, 't' 308, 'b' 268, +32 more |

- **LeCroy**: part = Internal_contrast_detail verbatim ('n/a' = whole floral unit, no internal contrast), or 'FOLIAGE' where species reads 'FOLIAGE (X)'. Non-flower parts kept: FOLIAGE 4, 'lower leaf' 2, 'upper leaf tips (red)' 8 (Castilleja), Bract/sepal labels. Each row is one file (replicate id in `extra` file=).
- **Shrestha2016**: part = 'flower/pollen' column (pollen 2). Origins: Australia/Newzealand/Macquarie Island. 14 NZ rows (codes GC-tip..WA) carry names that do not match their initials codes (names look shifted two rows; last two are Antennaria dioica / Antirrhinum majus): genus blank, name kept in `extra` label, flag=name_does_not_match_code_initials. 37 Australian rows (mostly orchids: Caladenia, Thelymitra, Corybas...) have color loci but empty 300-700 columns: dropped.
- **KempEllis**: No README. part = sheet name (upper vs lower petal surface of the same 80 labels). Labels with _A/_B, _site, ' UV' or '(site)' suffixes kept in `extra`; 'Gorteria diffusa_Buffels' appears twice per sheet (flagged). Whether columns are single flowers or means is not stated. 'sp'/'sp2' taxa have no epithet. 'Sheet1' is a header row only.
- **Coetzee**: Each column is a population mean (>=3 flowers), smoothed, shifted to remove negatives (README); no per-flower scans, no leaf spectra in the file. part = 'corolla' from README (sepals measured where they cover 2/3 of the corolla; not marked per column). Genus Erica for all (README); epithet parsed from the column label (E./Erica./E prefixes); spellings kept as in the label (heloiphila, mauritanica, vs sheet heliophila, mauratanica; tenius as in both). The 'species' sheet is a population key.
- **Dalrymple2014**: Only '10 flower spp spectra' has plant spectra; part = 'flower' from README. Dropped: 1,725 bird plumage spectra (sheet '20 bird spp spectra'); summary-stat sheets have no spectra. Epacris, Dillwynia, Leptospermum are given to genus only (species blank). Replicate 1-10 in `extra`.
- **Ohashi**: part = file-name part code verbatim ('' = principal area); `extra` part_desc from the folder's Specifications.txt or User_Guide (c/o); 5 folders explain codes only in a .tif (not parsed). Stage: e/m/l = early/middle/late (README); no 'before/after color change' label exists in the source. Undocumented stage codes kept verbatim: f (Rhododendron semibarbatum 20), s (Tilia japonica 20), em (Lonicera japonica 10). Odd names: Houttuynia_cordata-l.xls (no sample #), Youngia_japonica-e5c].xls (part 'c]'). Part codes not in the folder's key: 27 (Sisyrinchium 'm' 20, 7 singletons). Weigela_decora-l3io.xls has its header split at spaces; column order verified (Raw-Dark) and kept, flagged. All are petaloid areas (incl. showy bracts, sepals), no leaves (README: 10 flowers per stage).
- All sets are percent already (no rescaling). Spectra with any negative value (kept raw): Coetzee 0, Dalrymple2014 22, KempEllis 0, LeCroy 7, Ohashi 0, Shrestha2016 6.
- Dropped, no reflectance values in the source: Shrestha2016 37.
- Unreadable Ohashi files: 0.
- Nothing averaged here; species codes without names: none (all sets give names, except the 14 Shrestha rows above). Spot checks: `dryad_load.py --check`. Read the csv with keep_default_na=False (else pandas turns part 'n/a' into NaN).
