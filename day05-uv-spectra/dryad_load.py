"""Parse the six Dryad floral-reflectance sets into one tidy table (one row per spectrum, % reflectance 300-700 nm).
Inputs: raw/dryad/{LeCroy,Shrestha2016,KempEllis,Coetzee,Dalrymple2014,Ohashi}/ (read only; nothing in them is run).
Outputs: raw/dryad/spectra_long.csv.gz, raw/dryad/inventory.md; --check prints source vs parsed values for 3 spectra per set.
Run: .venv/bin/python -I dryad_load.py [--check]   (Ohashi: ~10k .xls read with 4 worker processes)
Builds no models and computes nothing across wavelengths beyond coverage counts."""

import collections
import csv
import io
import multiprocessing as mp
import os
import re
import sys
import time

import numpy as np
import openpyxl
import pandas as pd
import xlrd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "raw", "dryad")
NM = np.arange(300, 701)
WCOLS = [str(w) for w in NM]
META = ["set", "record_id", "genus", "species", "part", "extra", "source_file"]
OUT = os.path.join(D, "spectra_long.csv.gz")


def to_grid(wl, val):
    """Linear interpolation onto 300..700; NaN outside the source range and across gaps > 1.5x the source step."""
    wl, val = np.asarray(wl, float), np.asarray(val, float)
    ok = np.isfinite(wl) & np.isfinite(val)
    wl, val = wl[ok], val[ok]
    o = np.argsort(wl)
    wl, val = wl[o], val[o]
    if len(wl) < 2:
        return np.full(len(NM), np.nan)
    if np.any(np.diff(wl) == 0):
        raise ValueError("duplicate wavelengths in source grid")
    out = np.interp(NM, wl, val)
    step = np.median(np.diff(wl))
    i = np.searchsorted(wl, NM)  # wl[i-1] < nm <= wl[i]
    exact = (i < len(wl)) & (wl[np.minimum(i, len(wl) - 1)] == NM)
    lo, hi = np.clip(i - 1, 0, len(wl) - 1), np.clip(i, 0, len(wl) - 1)
    gap = (wl[hi] - wl[lo]) > 1.5 * step
    out[(NM < wl[0]) | (NM > wl[-1]) | (gap & ~exact)] = np.nan
    return out


def kv(**k):
    return "; ".join(f"{a}={b}" for a, b in k.items() if b not in (None, ""))


def split_name(s, sep):
    t = [x for x in s.strip().split(sep) if x]
    return (t[0], " ".join(t[1:])) if t else ("", "")


def read_csv_rows(path):
    raw = open(path, encoding="utf-8-sig", newline="").read()
    return list(csv.reader(io.StringIO(raw.replace("\r\n", "\n").replace("\r", "\n"))))


def wl_cols(header):
    idx = [
        i
        for i, h in enumerate(header)
        if re.fullmatch(r"\d{3}(\.\d+)?", str(h).strip())
    ]
    if idx != list(range(idx[0], idx[-1] + 1)):
        raise ValueError("wavelength columns not contiguous")
    return idx, [float(header[i]) for i in idx]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


# ---------------------------------------------------------------- per-set parsers: yield (meta dict, wl, values)
def lecroy():
    f = "LeCroy/LeCroy_etal_reflectance_spectra_final.csv"
    rows = read_csv_rows(os.path.join(D, f))
    h = next(i for i, r in enumerate(rows) if r[:2] == ["filename", "species"])
    idx, wl = wl_cols(rows[h])
    for r in rows[h + 1 :]:
        if not r or not r[0].strip():
            continue
        name = r[1].strip()
        m = re.fullmatch(r"FOLIAGE \((.+)\)", name)
        g, s = split_name(m.group(1) if m else name, " ")
        part = "FOLIAGE" if m else r[3].strip()
        yield (
            dict(
                record_id=f"LeCroy:{r[0]}",
                genus=g,
                species=s,
                part=part,
                extra=kv(
                    file=r[0], label=name, internal_contrast=r[2], spectrometer=r[4]
                ),
                source_file=f,
            ),
            wl,
            [num(r[i]) for i in idx],
        )


def shrestha():
    f = "Shrestha2016/ShresthaM_etal_reflect_spectra.csv"
    rows = read_csv_rows(os.path.join(D, f))
    h = next(i for i, r in enumerate(rows) if r and r[0] == "sample.origin")
    idx, wl = wl_cols(rows[h])
    for k, r in enumerate(rows[h + 1 :]):
        if not r or not r[2].strip():
            continue
        name = r[2].strip()
        base, _, suffix = name.partition(".")
        g, s = split_name(base, "_")
        flag = ""
        code = r[1].strip()
        # NZ rows use two-letter initials codes; from 'GC-tip' on the names no longer match them (see inventory)
        cm = re.fullmatch(r"([A-Z]{2})(-\w+)?", code)
        if r[0] == "Newzealand" and cm and cm.group(1) != (g[:1] + s[:1]).upper():
            flag, g, s = "name_does_not_match_code_initials", "", ""
        yield (
            dict(
                record_id=f"Shrestha2016:row{h + 2 + k}:{code}",
                genus=g,
                species=s,
                part=r[6].strip(),
                extra=kv(
                    origin=r[0],
                    sample_code=code,
                    label=name,
                    name_suffix=suffix,
                    flag=flag,
                ),
                source_file=f,
            ),
            wl,
            [num(r[i]) for i in idx],
        )


def kemp_ellis():
    f = "KempEllis/Upper and lower petal surfaces.xlsx"
    wb = openpyxl.load_workbook(os.path.join(D, f), read_only=True, data_only=True)
    for sheet in ["Upper petal surfaces", "Lower petal surfaces"]:
        rows = list(wb[sheet].iter_rows(values_only=True))
        assert rows[0][0] == "wl", sheet
        wl = [num(r[0]) for r in rows[1:]]
        labels = collections.Counter(rows[0][1:])
        for j, lab in enumerate(rows[0][1:], start=1):
            if lab is None:
                continue
            lab = str(lab).strip()
            site = re.search(r"\(([^)]*)\)\s*$", lab)
            base = lab[: site.start()].strip() if site else lab
            suf = ""
            if base.endswith(" UV"):
                base, suf = base[:-3], "UV"
            elif re.search(r"_\w+$", base):
                base, suf = base.rsplit("_", 1)
            g, s = split_name(base, " ")
            yield (
                dict(
                    record_id=f"KempEllis:{sheet.split()[0].lower()}:col{j}",
                    genus=g,
                    species=s,
                    part=sheet,
                    extra=kv(
                        label=lab,
                        label_suffix=suf,
                        site=site.group(1) if site else "",
                        flag="label_repeated_in_sheet"
                        if labels[rows[0][j]] > 1
                        else "",
                    ),
                    source_file=f,
                ),
                wl,
                [num(r[j]) for r in rows[1:]],
            )


def coetzee():
    f = "Coetzee/Erica.population.spectra.1.csv"
    rows = read_csv_rows(os.path.join(D, f))
    assert rows[0][0] == "wl"
    wl = [num(r[0]) for r in rows[1:]]
    for j, lab in enumerate(rows[0][1:], start=1):
        rest = (
            lab[6:]
            if lab.startswith("Erica.")
            else lab[2:]
            if lab.startswith("E.")
            else lab[1:]
        )
        ep = re.match(r"[a-z]+", rest).group(0)
        yield (
            dict(
                record_id=f"Coetzee:col{j}:{lab}",
                genus="Erica",
                species=ep,
                part="corolla",
                extra=kv(
                    label=lab, averaging="population mean of >=3 flowers (source)"
                ),
                source_file=f,
            ),
            wl,
            [num(r[j]) for r in rows[1:]],
        )


def dalrymple():
    f = "Dalrymple2014/Dalrymple et al. BJLS. data.xlsx"
    wb = openpyxl.load_workbook(os.path.join(D, f), read_only=True, data_only=True)
    rows = [
        r
        for r in wb["10 flower spp spectra"].iter_rows(values_only=True)
        if any(x is not None for x in r)
    ]
    wl = [num(r[0]) for r in rows[1:]]
    for j, lab in enumerate(rows[0][1:], start=1):
        if lab is None:
            continue
        m = re.fullmatch(r"(.*?)_*(\d+)", lab.strip())
        g, s = split_name(m.group(1), "_")
        yield (
            dict(
                record_id=f"Dalrymple2014:{lab}",
                genus=g,
                species=s,
                part="flower",
                extra=kv(label=lab, replicate=m.group(2)),
                source_file=f,
            ),
            wl,
            [num(r[j]) for r in rows[1:]],
        )


OH = os.path.join(D, "Ohashi", "Ohashi_etal", "Reflectance")
OH_STAGE = {"e": "early", "m": "middle", "l": "late"}


def ohashi_specs():
    spec = {}
    for d in os.listdir(OH):
        p = os.path.join(OH, d, "Specifications.txt")
        if os.path.exists(p):
            txt = open(p, encoding="utf-8", errors="replace").read().replace("\r", "\n")
            spec[d] = {
                a.strip(): b.strip()
                for a, b in re.findall(r"^\s*(\w+)\s*=\s*(.+)$", txt, re.MULTILINE)
            }
            if not spec[d]:
                spec[d] = {
                    "*": txt.strip()
                }  # e.g. "Please look up the specifications for Impatiens textori."
        elif os.path.exists(os.path.join(OH, d, "Specifications.tif")):
            spec[d] = {"*": "see Specifications.tif (image, not parsed)"}
    return spec


def ohashi_one(rel):
    """Worker: one .xls -> (rel, wl, val, error)."""
    try:
        sh = xlrd.open_workbook(os.path.join(OH, rel), on_demand=True).sheet_by_index(0)
        hdr = [str(x).strip() for x in sh.row_values(0)]
        wl = [num(x) for x in sh.col_values(0, 1)]
        val = [num(x) for x in sh.col_values(5, 1)]
        if hdr[0] == "Wavelength" and hdr[5] == "%T/R":
            return rel, wl, val, ""
        # one file's header is the standard one split at spaces; accept it only if column 5 is
        # 'Dark Subtracted' (= Raw - Dark) as in the standard layout, so column 6 is %T/R
        c = [np.array([num(x) for x in sh.col_values(k, 1)]) for k in range(5)]
        if " ".join(
            hdr
        ) == "Wavelength Raw Data Dark Reference Dark Subtracted" and np.allclose(
            c[4], c[1] - c[2], atol=1e-3
        ):
            return rel, wl, val, "SPLIT_HEADER"
        return rel, None, None, f"unexpected header {hdr[:7]}"
    except Exception as e:  # reported in inventory, never silently dropped
        return rel, None, None, f"{type(e).__name__}: {e}"


def ohashi(errors):
    spec = ohashi_specs()
    rels = sorted(
        os.path.join(d, fn)
        for d in os.listdir(OH)
        if os.path.isdir(os.path.join(OH, d))
        for fn in os.listdir(os.path.join(OH, d))
        if fn.endswith(".xls") and not fn.startswith("._")
    )
    with mp.Pool(4) as pool:
        res = pool.map(ohashi_one, rels, chunksize=64)
    for rel, wl, val, err in res:
        d, fn = rel.split(os.sep)
        if err and err != "SPLIT_HEADER":
            errors.append((rel, err))
            continue
        stem = fn[:-4]
        code = stem[stem.rfind("-") + 1 :]
        m = re.fullmatch(r"(em|[a-z])(\d*)(.*)", code)
        stage, sample, part = m.groups()
        sp = spec.get(d, {})
        if part == "":
            desc = "principal area (no part code; User_Guide)"
        elif part in sp:
            desc = sp[part]
        elif "*" in sp:
            desc = sp["*"]
        elif not sp and part in ("c", "o"):
            desc = {"c": "central area (User_Guide)", "o": "outer area (User_Guide)"}[
                part
            ]
        else:
            desc = "undocumented code"
        g, s = split_name(d.strip(), "_")
        yield (
            dict(
                record_id=f"Ohashi:{d.strip()}/{stem}",
                genus=g,
                species=s,
                part=part,
                extra=kv(
                    stage=stage,
                    stage_name=OH_STAGE.get(stage, "undocumented"),
                    sample=sample or "none",
                    part_desc=desc,
                    flag="header_split_at_spaces" if err else "",
                ),
                source_file="Ohashi/Ohashi_etal/Reflectance/" + rel,
            ),
            wl,
            val,
        )


SETS = ["LeCroy", "Shrestha2016", "KempEllis", "Coetzee", "Dalrymple2014", "Ohashi"]


def build():
    t0 = time.time()
    errors, metas, mats = [], [], []
    gens = dict(
        LeCroy=lecroy,
        Shrestha2016=shrestha,
        KempEllis=kemp_ellis,
        Coetzee=coetzee,
        Dalrymple2014=dalrymple,
        Ohashi=lambda: ohashi(errors),
    )
    for name in SETS:
        n0 = len(metas)
        for meta, wl, val in gens[name]():
            metas.append(dict(set=name, **meta))
            mats.append(to_grid(wl, val))
        print(
            f"{name}: {len(metas) - n0} spectra ({time.time() - t0:.0f} s)", flush=True
        )
    df = pd.concat(
        [pd.DataFrame(metas)[META], pd.DataFrame(np.vstack(mats), columns=WCOLS)],
        axis=1,
    )
    empty = (
        df[WCOLS].isna().all(axis=1)
    )  # rows with labels but no reflectance values in the source
    dropped = df[empty].groupby("set").record_id.apply(list).to_dict()
    df = df[~empty].reset_index(drop=True)
    if df.record_id.duplicated().any():
        raise ValueError(
            f"duplicate record_id: {df.record_id[df.record_id.duplicated()].tolist()[:5]}"
        )
    # every source is documented (or, for KempEllis, plainly) in percent; a 0-1 set would show up here
    q = df.groupby("set")[WCOLS].max().max(axis=1)
    if (q <= 1.5).any():
        raise ValueError(
            f"set(s) look 0-1 scaled, check before scaling: {q[q <= 1.5].to_dict()}"
        )
    df.to_csv(OUT, index=False, float_format="%.6g")
    inventory(df, errors, dropped)
    print(
        f"wrote {OUT} ({len(df)} rows), inventory.md; {len(errors)} Ohashi files unreadable; "
        f"{time.time() - t0:.0f} s total"
    )


def top(c, n):
    items = c.most_common()
    s = ", ".join(f"'{k}' {v}" for k, v in items[:n])
    return s + (f", +{len(items) - n} more" if len(items) > n else "")


NOTES = {
    "LeCroy": "part = Internal_contrast_detail verbatim ('n/a' = whole floral unit, no internal contrast), or 'FOLIAGE' "
    "where species reads 'FOLIAGE (X)'. Non-flower parts kept: FOLIAGE 4, 'lower leaf' 2, 'upper leaf tips "
    "(red)' 8 (Castilleja), Bract/sepal labels. Each row is one file (replicate id in `extra` file=).",
    "Shrestha2016": "part = 'flower/pollen' column (pollen 2). Origins: Australia/Newzealand/Macquarie Island. 14 NZ rows "
    "(codes GC-tip..WA) carry names that do not match their initials codes (names look shifted two rows; "
    "last two are Antennaria dioica / Antirrhinum majus): genus blank, name kept in `extra` label, "
    "flag=name_does_not_match_code_initials. 37 Australian rows (mostly orchids: Caladenia, Thelymitra, "
    "Corybas...) have color loci but empty 300-700 columns: dropped.",
    "KempEllis": "No README. part = sheet name (upper vs lower petal surface of the same 80 labels). Labels with _A/_B, "
    "_site, ' UV' or '(site)' suffixes kept in `extra`; 'Gorteria diffusa_Buffels' appears twice per sheet "
    "(flagged). Whether columns are single flowers or means is not stated. 'sp'/'sp2' taxa have no epithet. "
    "'Sheet1' is a header row only.",
    "Coetzee": "Each column is a population mean (>=3 flowers), smoothed, shifted to remove negatives (README); no "
    "per-flower scans, no leaf spectra in the file. part = 'corolla' from README (sepals measured where "
    "they cover 2/3 of the corolla; not marked per column). Genus Erica for all (README); epithet parsed from "
    "the column label (E./Erica./E prefixes); spellings kept as in the label (heloiphila, mauritanica, "
    "vs sheet heliophila, mauratanica; tenius as in both). The 'species' sheet is a population key.",
    "Dalrymple2014": "Only '10 flower spp spectra' has plant spectra; part = 'flower' from README. Dropped: 1,725 bird "
    "plumage spectra (sheet '20 bird spp spectra'); summary-stat sheets have no spectra. "
    "Epacris, Dillwynia, Leptospermum are given to genus only (species blank). Replicate 1-10 in `extra`.",
    "Ohashi": "part = file-name part code verbatim ('' = principal area); `extra` part_desc from the folder's "
    "Specifications.txt or User_Guide (c/o); 5 folders explain codes only in a .tif (not parsed). Stage: "
    "e/m/l = early/middle/late (README); no 'before/after color change' label exists in the source. "
    "Undocumented stage codes kept verbatim: f (Rhododendron semibarbatum 20), s (Tilia japonica 20), em "
    "(Lonicera japonica 10). Odd names: Houttuynia_cordata-l.xls (no sample #), Youngia_japonica-e5c].xls "
    "(part 'c]'). Part codes not in the folder's key: 27 (Sisyrinchium 'm' 20, 7 singletons). "
    "Weigela_decora-l3io.xls has its header split at spaces; column order verified (Raw-Dark) and kept, flagged. "
    "All are petaloid areas (incl. showy bracts, sepals), no leaves (README: 10 flowers per stage).",
}


def inventory(df, errors, dropped):
    full = df[WCOLS].notna().all(axis=1)
    L = [
        "# Dryad floral-reflectance inventory (dryad_load.py)",
        "",
        "| set | spectra | full 300-700 | species | part labels (count) |",
        "|---|---|---|---|---|",
    ]
    for s in SETS:
        x = df[df.set == s]
        sp = x[(x.genus != "") & (x.species != "")][
            ["genus", "species"]
        ].drop_duplicates()
        L.append(
            f"| {s} | {len(x)} | {int(full[x.index].sum())} | {len(sp)} | "
            f"{top(collections.Counter(x.part), 6).replace('|', '/')} |"
        )
    L.append("")
    for s in SETS:
        L.append(f"- **{s}**: {NOTES[s]}")
    neg = (df[WCOLS] < 0).any(axis=1).groupby(df.set).sum()
    L.append(
        "- All sets are percent already (no rescaling). Spectra with any negative value (kept raw): "
        + ", ".join(f"{k} {v}" for k, v in neg.items())
        + "."
    )
    L.append(
        "- Dropped, no reflectance values in the source: "
        + (
            ", ".join(f"{k} {len(v)}" for k, v in dropped.items())
            if dropped
            else "none"
        )
        + "."
    )
    L.append(
        f"- Unreadable Ohashi files: {len(errors)}"
        + (": " + "; ".join(f"{a} ({b})" for a, b in errors) if errors else ".")
    )
    L.append(
        "- Nothing averaged here; species codes without names: none (all sets give names, except the 14 "
        "Shrestha rows above). Spot checks: `dryad_load.py --check`. Read the csv with keep_default_na=False (else pandas turns part 'n/a' into NaN)."
    )
    open(os.path.join(D, "inventory.md"), "w").write("\n".join(L) + "\n")


# ---------------------------------------------------------------- independent re-read of source cells
def check(n=3, wls=(300, 523, 700)):
    df = pd.read_csv(OUT, dtype={c: str for c in META})
    df[META] = df[META].fillna("")
    rng = np.random.default_rng(6)
    for s in SETS:
        x = df[df.set == s]
        pick = list(rng.choice(len(x), n, replace=False))
        pick += [k for k in range(len(x)) if "flag=" in x.extra.iloc[k]][
            :1
        ]  # plus one flagged row
        for i in pick:
            r = x.iloc[i]
            src = source_values(r, wls)
            par = [r[str(w)] for w in wls]
            ok = all(np.isclose(a, b, rtol=1e-5, atol=1e-6) for a, b in zip(src, par))
            print(
                f"{'OK ' if ok else 'BAD'} {r.record_id[:70]:70s} part={r.part!r:28.28s} "
                + "  ".join(
                    f"{w}nm src={a:.5g} parsed={b:.5g}"
                    for w, a, b in zip(wls, src, par)
                )
            )


def source_values(r, wls):
    """Look the cells up by the source's own labels (row/column header text), not via the parser."""
    p = os.path.join(D, r.source_file)
    ex = dict(kv.split("=", 1) for kv in r.extra.split("; ") if "=" in kv)
    if r.set == "Ohashi":
        sh = xlrd.open_workbook(p).sheet_by_index(0)
        h = sh.row_values(0)
        col = (
            h.index("%T/R") if "%T/R" in h else 5
        )  # split-header file: positional, as documented
        look = {sh.cell_value(k, 0): sh.cell_value(k, col) for k in range(1, sh.nrows)}
        return [look[float(w)] for w in wls]
    if r.set in ("LeCroy", "Shrestha2016"):
        t = pd.read_csv(
            io.StringIO(
                open(p, encoding="utf-8-sig")
                .read()
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            ),
            header=None,
            dtype=str,
        )
        if r.set == "LeCroy":
            hdr = t.index[(t[0] == "filename") & (t[1] == "species")][0]
            row = t.index[t[0] == ex["file"]][0]
        else:
            hdr = t.index[t[0] == "sample.origin"][0]
            row = int(r.record_id.split(":")[1][3:]) - 1
            assert t.loc[row, 1] == ex["sample_code"]
        cols = {t.loc[hdr, c]: c for c in t.columns}
        return [float(t.loc[row, cols[str(w)]]) for w in wls]
    if r.set == "Coetzee":
        t = pd.read_csv(p).set_index("wl")
        return [t.loc[w, ex["label"]] for w in wls]
    if r.set == "KempEllis":
        ws = openpyxl.load_workbook(p, data_only=True)[r.part]
        j = int(r.record_id.rsplit("col", 1)[1]) + 1
        assert str(ws.cell(1, j).value).strip() == ex["label"]
        rows = {
            ws.cell(k, 1).value: ws.cell(k, j).value for k in range(2, ws.max_row + 1)
        }
        return [float(rows[w]) for w in wls]
    if r.set == "Dalrymple2014":
        t = pd.read_excel(p, sheet_name="10 flower spp spectra", index_col=0, nrows=401)
        return [t.loc[w, ex["label"]] for w in wls]
    raise KeyError(r.set)


if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
