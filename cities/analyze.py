#!/usr/bin/env python3
"""Collect city results into tables, figures, a report and website data.

    python cities/analyze.py --results cities/results --out cities/analysis

Output layout::

    analysis/
      report.md                    one page per experiment, all numbers in one place
      tables/all_runs.csv          every run, one row
      tables/E1_penetration.{csv,tex}   TTS, PA, CT per city x controller x share
      tables/E1_cav_benefit.{csv,tex}   TTS change against 0 % CAV
      tables/E2_time_gap.{csv,tex}
      tables/E3_demand.{csv,tex}
      tables/E4_heterogeneity.{csv,tex}
      tables/E5_lost_time.{csv,tex}
      tables/networks.{csv,tex}    size of each city model
      figures/*.pdf, figures/*.png
      web/                         JSON for the project page (docs/data/cities)
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

CTL_LABEL = {"ft": "FT", "dpft": "DPFT", "mp": "MP"}
CTL_COLOR = {"ft": "#8A94A6", "dpft": "#E0A526", "mp": "#0B5FCC"}
CITY_ORDER = ["friedrichshain", "prenzlauerberg", "mitte", "tiergarten", "barcelona", "athens", "sanfrancisco", "shanghai"]
CITY_LABEL = {"friedrichshain": "Friedrichshain", "prenzlauerberg": "Prenzlauer Berg",
              "mitte": "Mitte", "tiergarten": "Tiergarten", "barcelona": "Barcelona", "athens": "Athens",
              "sanfrancisco": "San Francisco", "shanghai": "Shanghai"}
HET_LABEL = {None: "uniform", "west": "CAVs from the west", "inner": "CAVs from the centre", "long": "CAVs on long trips"}


def load(results: Path) -> pd.DataFrame:
    rows = []
    for p in sorted(results.glob("*/*.json")):
        if p.name == "geometry.json":
            continue
        r = json.loads(p.read_text())
        j = r["job"]
        rows.append(dict(name=r["name"], exp=j["exp"], city=j["city"], ctl=j["ctl"], share=j["share"],
                         tau_cav=j["tau_cav"], demand=j["demand"], lost=j["lost"], cycle=j["cycle"],
                         het=j["het"], TTS=r["TTS"], PA=r["PA"], CT=r["CT"], cleared=r["cleared"],
                         TTS_queue=r["TTS_queue"], TTS_hdv=r["TTS_hdv_phys"], TTS_cav=r["TTS_cav_phys"],
                         entered=r["entered"], exited=r["exited"], residual=r["max_residual"],
                         runtime_s=r["runtime_s"], file=str(p)))
    if not rows:
        raise SystemExit(f"no results found under {results}")
    df = pd.DataFrame(rows)
    present = set(df["city"])
    order = [c for c in CITY_ORDER if c in present] + sorted(present - set(CITY_ORDER))
    for c in order:
        CITY_LABEL.setdefault(c, c.title())
    df["city"] = pd.Categorical(df["city"], order, ordered=True)
    return df


def base_runs(df):
    """E1 is the reference: tau_CAV 0.9 s, base demand, no lost time, C = 60 s, uniform mix."""
    return df[df.exp == "E1"]


def with_reference(df, sub):
    """Add the matching E1 runs so that sweeps contain their base point."""
    return pd.concat([sub, base_runs(df)], ignore_index=True)


def grid(plt, n, **kw):
    """Small multiples in rows of four."""
    import math
    ncol = min(4, n)
    nrow = math.ceil(n / ncol)
    fig, ax = plt.subplots(nrow, ncol, figsize=(2.3 * ncol, 2.3 * nrow), squeeze=False, **kw)
    ax = ax.ravel()
    for extra in ax[n:]:
        extra.set_visible(False)
    return fig, ax[:n]


def tex(table: pd.DataFrame, path: Path, caption: str, label: str, fmt="{:.1f}"):
    body = table.to_latex(float_format=lambda v: fmt.format(v), escape=True, na_rep="--", multicolumn_format="c")
    path.write_text("\\begin{table}[t]\n\\centering\n\\caption{" + caption + "}\n\\label{" + label + "}\n"
                    "\\footnotesize\n" + body + "\\end{table}\n")


def save(table: pd.DataFrame, tables: Path, stem: str, caption: str, fmt="{:.1f}"):
    table.to_csv(tables / f"{stem}.csv")
    tex(table, tables / f"{stem}.tex", caption, "tab:" + stem.lower(), fmt)


def mark_uncleared(v, cleared):
    return f"{v:.1f}" if cleared else f"{v:.1f}*"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(Path(__file__).parent / "results"))
    ap.add_argument("--out", default=str(Path(__file__).parent / "analysis"))
    a = ap.parse_args()
    results, out = Path(a.results), Path(a.out)
    tables, figs, web = out / "tables", out / "figures", out / "web"
    for d in (tables, figs, web):
        d.mkdir(parents=True, exist_ok=True)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.25, "savefig.dpi": 200, "font.family": "serif"})

    df = load(results)
    df.drop(columns=["file"]).to_csv(tables / "all_runs.csv", index=False)
    cities = list(df["city"].cat.categories)
    report = ["# MIXSim on four Berlin district networks", "",
              f"{len(df)} runs. TTS in veh h, PA in veh, CT in min after the end of the 1 h demand period. "
              "A run that does not clear within the 3 h clearance window is marked with x in the figures "
              "and listed at the end of this report. Its TTS is a lower bound.", ""]
    n_unclear = int((~df.cleared).sum())
    report.append(f"Runs that did not clear: {n_unclear} of {len(df)}. "
                  f"Largest conservation residual: {df.residual.abs().max():.2e} veh.")
    report.append("")

    # networks
    geo_rows = []
    for c in cities:
        g = results / c / "geometry.json"
        if g.exists():
            G = json.loads(g.read_text())
            st = G["stats"]
            geo_rows.append(dict(city=CITY_LABEL[c], **{k: st[k] for k in st if isinstance(st[k], (int, float))}))
    if geo_rows:
        net_tab = pd.DataFrame(geo_rows).set_index("city")
        save(net_tab, tables, "networks", "Size of the city models.", "{:.0f}")
        report += ["## Networks", "", net_tab.to_markdown(), ""]

    # E1
    e1 = base_runs(df)
    if len(e1):
        piv = e1.pivot_table(index=["city", "ctl"], columns="share", values=["TTS", "PA", "CT"], observed=True)
        piv = piv.rename(index=CTL_LABEL, level=1).rename(index=CITY_LABEL, level=0)
        piv.columns = [f"{m} {int(s * 100)}%" for m, s in piv.columns]
        save(piv, tables, "E1_penetration", "TTS [veh h], PA [veh] and CT [min] by CAV share and control.")
        ref = e1[e1.share == 0].set_index(["city", "ctl"])["TTS"]
        e1b = e1.assign(dTTS=100 * (e1.TTS / e1.set_index(["city", "ctl"]).index.map(ref).values - 1))
        ben = e1b.pivot_table(index=["city", "ctl"], columns="share", values="dTTS", observed=True)
        ben = ben.rename(index=CTL_LABEL, level=1).rename(index=CITY_LABEL, level=0)
        ben.columns = [f"{int(s * 100)}%" for s in ben.columns]
        save(ben, tables, "E1_cav_benefit", "TTS change [\\%] against 0\\% CAV under the same controller.")
        mpref = e1[e1.ctl == "mp"].set_index(["city", "share"])["TTS"]
        e1c = e1.assign(vsMP=100 * (e1.TTS / e1.set_index(["city", "share"]).index.map(mpref).values - 1))
        vs = e1c[e1c.ctl != "mp"].pivot_table(index=["city", "ctl"], columns="share", values="vsMP", observed=True)
        vs = vs.rename(index=CTL_LABEL, level=1).rename(index=CITY_LABEL, level=0)
        vs.columns = [f"{int(s * 100)}%" for s in vs.columns]
        save(vs, tables, "E1_vs_mp", "TTS of FT and DPFT relative to MP [\\%] at the same CAV share.")
        report += ["## E1 CAV penetration and signal control", "", "TTS [veh h]", "",
                   e1.pivot_table(index=["city", "ctl"], columns="share", values="TTS", observed=True)
                   .rename(index=CTL_LABEL, level=1).rename(index=CITY_LABEL, level=0).round(1).to_markdown(), "",
                   "TTS change against 0 % CAV [%]", "", ben.round(1).to_markdown(), "",
                   "FT and DPFT against MP at the same share [%]", "", vs.round(1).to_markdown(), ""]

        fig, axes = grid(plt, len(cities), sharey=False)
        for ax, c in zip(np.atleast_1d(axes), cities):
            for ctl in ("ft", "dpft", "mp"):
                s = e1[(e1.city == c) & (e1.ctl == ctl)].sort_values("share")
                ax.plot(100 * s.share, s.TTS, "o-", ms=3, color=CTL_COLOR[ctl], label=CTL_LABEL[ctl])
                for _, r in s[~s.cleared].iterrows():
                    ax.plot(100 * r.share, r.TTS, "x", color="k", ms=6)
            ax.set_title(CITY_LABEL[c])
            ax.set_xlabel("CAV share [%]")
        np.atleast_1d(axes)[0].set_ylabel("TTS [veh h]")
        np.atleast_1d(axes)[0].legend(frameon=False)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E1_tts_vs_share.{ext}")
        plt.close(fig)

        fig, axes = grid(plt, len(cities), sharey=True)
        for ax, c in zip(np.atleast_1d(axes), cities):
            for ctl in ("ft", "dpft", "mp"):
                s = e1b[(e1b.city == c) & (e1b.ctl == ctl)].sort_values("share")
                ax.plot(100 * s.share, s.dTTS, "o-", ms=3, color=CTL_COLOR[ctl], label=CTL_LABEL[ctl])
            ax.axhline(0, color="k", lw=0.6)
            ax.set_title(CITY_LABEL[c])
            ax.set_xlabel("CAV share [%]")
        np.atleast_1d(axes)[0].set_ylabel("TTS change vs 0% CAV [%]")
        np.atleast_1d(axes)[0].legend(frameon=False)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E1_tts_change.{ext}")
        plt.close(fig)

        # time series of vehicles in the system, MP, all shares
        fig, axes = grid(plt, len(cities), sharey=False)
        cmap = plt.get_cmap("viridis")
        for ax, c in zip(np.atleast_1d(axes), cities):
            for s in sorted(e1.share.unique()):
                row = e1[(e1.city == c) & (e1.ctl == "mp") & (e1.share == s)]
                if not len(row):
                    continue
                r = json.loads(Path(df.loc[row.index[0], "file"]).read_text())
                ax.plot(r["series"]["t_min"], r["series"]["system"], color=cmap(s * 0.9), lw=1.2,
                        label=f"{int(s * 100)}%")
            ax.axvline(60, color="k", lw=0.5, ls=":")
            ax.set_title(CITY_LABEL[c] + " (MP)")
            ax.set_xlabel("time [min]")
        np.atleast_1d(axes)[0].set_ylabel("vehicles in system")
        h, l = np.atleast_1d(axes)[0].get_legend_handles_labels()
        fig.legend(h, l, title="CAV share", frameon=False, loc="center right", fontsize=7, title_fontsize=7)
        fig.subplots_adjust(right=0.9)
        fig.tight_layout(rect=(0, 0, 0.91, 1))
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E1_system_vehicles_mp.{ext}")
        plt.close(fig)

        # class split of physical TTS
        fig, axes = grid(plt, len(cities), sharey=False)
        for ax, c in zip(np.atleast_1d(axes), cities):
            s = e1[(e1.city == c) & (e1.ctl == "mp")].sort_values("share")
            x = 100 * s.share
            ax.bar(x, s.TTS_hdv, width=15, color="#E0A526", label="HDV on links")
            ax.bar(x, s.TTS_cav, width=15, bottom=s.TTS_hdv, color="#0B5FCC", label="CAV on links")
            ax.bar(x, s.TTS_queue, width=15, bottom=s.TTS_hdv + s.TTS_cav, color="#C9CED8", label="origin queues")
            ax.set_title(CITY_LABEL[c] + " (MP)")
            ax.set_xlabel("CAV share [%]")
        np.atleast_1d(axes)[0].set_ylabel("TTS [veh h]")
        np.atleast_1d(axes)[0].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E1_tts_split_mp.{ext}")
        plt.close(fig)

        # cross-city summary: CAV benefit at 100 % and controller ranking
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, max(2.8, 0.55 * len(cities) + 0.6)), gridspec_kw=dict(width_ratios=[1, 1.25]))
        w = 0.26
        xs = np.arange(len(cities))
        for k, ctl in enumerate(("ft", "dpft", "mp")):
            vals = [float(e1b[(e1b.city == c) & (e1b.ctl == ctl) & (e1b.share == 1.0)].dTTS.iloc[0]) for c in cities]
            ax1.bar(xs + (k - 1) * w, vals, w, color=CTL_COLOR[ctl], label=CTL_LABEL[ctl])
        ax1.set_xticks(xs, [CITY_LABEL[c] for c in cities], rotation=35, ha="right")
        ax1.set_ylabel("TTS change, 0 to 100 % CAV [%]")
        ax1.axhline(0, color="k", lw=0.6)
        ax1.legend(frameon=False, fontsize=7)
        ax1.set_title("CAV benefit under each controller")
        shares = sorted(e1.share.unique())
        rows, labels = [], []
        for c in cities:
            for ctl in ("ft", "dpft", "mp"):
                r = []
                for sh in shares:
                    sub = e1[(e1.city == c) & (e1.share == sh)]
                    best = float(sub.TTS.min())
                    r.append(100 * (float(sub[sub.ctl == ctl].TTS.iloc[0]) / best - 1))
                rows.append(r)
                labels.append(f"{CITY_LABEL[c]} {CTL_LABEL[ctl]}")
        M = np.array(rows)
        im = ax2.imshow(M, cmap="Blues_r", vmin=0, vmax=30, aspect="auto")
        for (i, j), v in np.ndenumerate(M):
            ax2.text(j, i, "best" if v < 0.05 else f"+{v:.0f}", ha="center", va="center", fontsize=6,
                     color="white" if v < 12 else "black")
        ax2.set_yticks(range(len(labels)), labels, fontsize=6)
        ax2.set_xticks(range(len(shares)), [f"{int(s * 100)}%" for s in shares])
        ax2.set_xlabel("CAV share")
        ax2.set_title("TTS above the best controller [%]")
        ax2.grid(False)
        for i in range(3, len(labels), 3):
            ax2.axhline(i - 0.5, color="white", lw=1.5)
        fig.colorbar(im, ax=ax2, fraction=0.04, pad=0.02)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"summary_cav_benefit_and_ranking.{ext}")
        plt.close(fig)

    # E2 time gap
    e2 = df[df.exp == "E2"]
    if len(e2):
        e2f = with_reference(df, e2)
        e2f = e2f[(e2f.ctl == "mp") & (e2f.share > 0)]
        piv = e2f.pivot_table(index=["city", "tau_cav"], columns="share", values="TTS", observed=True)
        piv.columns = [f"{int(s * 100)}%" for s in piv.columns]
        piv = piv.rename(index=CITY_LABEL, level=0)
        save(piv, tables, "E2_time_gap", "TTS [veh h] under MP by CAV time gap and CAV share.")
        report += ["## E2 CAV time gap (MP)", "", "TTS [veh h]. The HDV time gap is 1.3 s, so tau_CAV = 1.3 s means "
                   "CAVs that only differ by label, and 1.8-2.6 s are conservative CAVs.", "", piv.round(1).to_markdown(), ""]
        fig, axes = grid(plt, len(cities))
        for ax, c in zip(np.atleast_1d(axes), cities):
            for s in sorted(e2f.share.unique()):
                d = e2f[(e2f.city == c) & (e2f.share == s)].sort_values("tau_cav")
                ax.plot(d.tau_cav, d.TTS, "o-", ms=3, color=cmap(s * 0.9), label=f"{int(s * 100)}%")
            zero = e1[(e1.city == c) & (e1.ctl == "mp") & (e1.share == 0)]
            if len(zero):
                ax.axhline(float(zero.TTS.iloc[0]), color="k", lw=0.8, ls="--")
            ax.set_title(CITY_LABEL[c])
            ax.set_xlabel(r"$\tau_{CAV}$ [s]")
        np.atleast_1d(axes)[0].set_ylabel("TTS [veh h]")
        np.atleast_1d(axes)[0].legend(frameon=False, title="CAV")
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E2_time_gap.{ext}")
        plt.close(fig)

    # E3 demand
    e3 = df[df.exp == "E3"]
    if len(e3):
        e3f = with_reference(df, e3)
        e3f = e3f[e3f.ctl.isin(["ft", "mp"]) & e3f.share.isin([0.0, 0.5, 1.0])]
        piv = e3f.pivot_table(index=["city", "ctl", "share"], columns="demand", values="TTS", observed=True)
        piv.columns = [f"x{d:.1f}" for d in piv.columns]
        piv = piv.rename(index=CITY_LABEL, level=0).rename(index=CTL_LABEL, level=1)
        save(piv, tables, "E3_demand", "TTS [veh h] by demand level (multiple of the base demand).")
        report += ["## E3 demand level", "", piv.round(1).to_markdown(), ""]
        fig, axes = grid(plt, len(cities))
        for ax, c in zip(np.atleast_1d(axes), cities):
            for ctl, ls in (("ft", "--"), ("mp", "-")):
                for s in (0.0, 0.5, 1.0):
                    d = e3f[(e3f.city == c) & (e3f.ctl == ctl) & (e3f.share == s)].sort_values("demand")
                    ax.plot(d.demand, d.TTS, ls, marker="o", ms=3, color=cmap(s * 0.9),
                            label=f"{CTL_LABEL[ctl]} {int(s * 100)}%")
            ax.set_yscale("log")
            ax.set_title(CITY_LABEL[c])
            ax.set_xlabel("demand multiplier")
        np.atleast_1d(axes)[0].set_ylabel("TTS [veh h]")
        np.atleast_1d(axes)[0].legend(frameon=False, fontsize=6)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E3_demand.{ext}")
        plt.close(fig)

    # E4 heterogeneity
    e4 = df[df.exp == "E4"]
    if len(e4):
        uni = e1[(e1.share == 0.5) & e1.ctl.isin(["ft", "mp"])]
        e4f = pd.concat([e4, uni], ignore_index=True)
        e4f["mix"] = e4f.het.map(lambda h: HET_LABEL.get(h if isinstance(h, str) else None))
        piv = e4f.pivot_table(index=["city", "ctl"], columns="mix", values="TTS", observed=True)
        cols = [HET_LABEL[k] for k in (None, "west", "inner", "long") if HET_LABEL[k] in piv.columns]
        piv = piv[cols]
        rel = piv.div(piv["uniform"], axis=0).sub(1).mul(100)
        piv = piv.rename(index=CITY_LABEL, level=0).rename(index=CTL_LABEL, level=1)
        rel = rel.rename(index=CITY_LABEL, level=0).rename(index=CTL_LABEL, level=1)
        save(piv, tables, "E4_heterogeneity", "TTS [veh h] at a 50\\% network CAV share with different spatial mixes.")
        save(rel, tables, "E4_heterogeneity_rel", "TTS change [\\%] of spatial mixes against the uniform 50\\% mix.")
        report += ["## E4 spatially heterogeneous composition (50 % CAV overall)", "",
                   "Half of the trips (by volume) are all CAV and the other half all HDV.", "",
                   piv.round(1).to_markdown(), "", "change against uniform [%]", "", rel.round(1).to_markdown(), ""]

        fig, axes = grid(plt, len(cities), sharey=True)
        mixes = [HET_LABEL[k] for k in ("west", "inner", "long")]
        for ax, c in zip(np.atleast_1d(axes), cities):
            for k, ctl in enumerate(("ft", "mp")):
                vals = [float(rel.loc[(CITY_LABEL[c], CTL_LABEL[ctl]), m]) for m in mixes]
                ax.bar(np.arange(3) + (k - 0.5) * 0.38, vals, 0.38, color=CTL_COLOR[ctl], label=CTL_LABEL[ctl])
            ax.axhline(0, color="k", lw=0.6)
            ax.set_xticks(range(3), ["west", "centre", "long trips"], fontsize=7)
            ax.set_title(CITY_LABEL[c])
        np.atleast_1d(axes)[0].set_ylabel("TTS vs uniform 50 % mix [%]")
        np.atleast_1d(axes)[0].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E4_spatial_mix.{ext}")
        plt.close(fig)

    # E5 lost time
    e5 = df[df.exp == "E5"]
    if len(e5):
        piv = e5.pivot_table(index=["city", "ctl", "cycle"], columns="share", values="TTS", observed=True)
        piv.columns = [f"{int(s * 100)}%" for s in piv.columns]
        piv = piv.rename(index=CITY_LABEL, level=0).rename(index=CTL_LABEL, level=1)
        save(piv, tables, "E5_lost_time", "TTS [veh h] with 5 s lost time per phase change, by cycle length.")
        report += ["## E5 lost time (5 s per phase change) and cycle length", "", piv.round(1).to_markdown(), ""]
        fig, axes = grid(plt, len(cities))
        for ax, c in zip(np.atleast_1d(axes), cities):
            for ctl in ("ft", "dpft", "mp"):
                for s, ls in ((0.0, ":"), (0.5, "--"), (1.0, "-")):
                    d = e5[(e5.city == c) & (e5.ctl == ctl) & (e5.share == s)].sort_values("cycle")
                    ax.plot(d.cycle, d.TTS, ls, marker="o", ms=3, color=CTL_COLOR[ctl],
                            label=f"{CTL_LABEL[ctl]} {int(s * 100)}%")
            ax.set_title(CITY_LABEL[c])
            ax.set_xlabel("cycle [s]")
        np.atleast_1d(axes)[0].set_ylabel("TTS [veh h]")
        np.atleast_1d(axes)[0].legend(frameon=False, fontsize=6, ncol=1)
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(figs / f"E5_lost_time.{ext}")
        plt.close(fig)

    # runtime
    rt = df.groupby("city", observed=True).runtime_s.describe()[["count", "mean", "max"]]
    report += ["## Runtime per run [s]", "", rt.round(0).to_markdown(), ""]
    unc = df[~df.cleared]
    report += ["## Runs that did not clear", ""]
    report += [f"- {n} (TTS >= {t:.1f} veh h)" for n, t in zip(unc.name, unc.TTS)] or ["none"]
    report.append("")
    (out / "report.md").write_text("\n".join(report))

    # website data: geometry + replays of E1 and E4, plus a summary table
    summary = []
    for c in cities:
        g = results / c / "geometry.json"
        (web / c).mkdir(exist_ok=True)
        if g.exists():
            shutil.copy(g, web / c / "geometry.json")
        for _, r in df[(df.city == c) & df.exp.isin(["E1", "E4"])].iterrows():
            rec = json.loads(Path(r.file).read_text())
            key = f"{r.ctl}_{r.het}" if isinstance(r.het, str) else f"{r.ctl}_{int(round(r.share * 100))}"
            small = dict(name=rec["name"], TTS=rec["TTS"], PA=rec["PA"], CT=rec["CT"], cleared=rec["cleared"],
                         series=rec["series"], frames=rec.get("frames"), links=rec["links"])
            (web / c / f"{key}.json").write_text(json.dumps(small, separators=(",", ":")))
    for _, r in df.iterrows():
        summary.append({k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in
                        r.drop(labels=["file"]).items() if k != "city"} | dict(city=str(r.city)))
    (web / "runs.json").write_text(json.dumps(summary, separators=(",", ":"), default=str))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
