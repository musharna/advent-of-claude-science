"""Audit of day01 bent-plant claim. Modes:
pc NAME            -> rerun published strict / angle-free score (positive control)
hinge NAME CM      -> hinge moved CM along the stem, code's own fold angle kept, then +-30 deg angle-free
wrong NAME OTHER   -> NAME's unfold scored (strict + angle-free) against OTHER's hand silhouette
Runs on a copy of the repo code in sandbox/ (data symlinked read-only)."""

import os
import signal
import sys
import time
from multiprocessing import Pool

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "sandbox", "unfold"))
import numpy as np
import unfold

signal.alarm(580)  # after the imports reset alarms
d, render, marks = unfold.d, unfold.render, unfold.marks


def setup(name):
    key, b, t = unfold.BATCH[name]
    L = unfold.load_layers(key, key)
    base = marks.snap(L["A"], np.array(b, float))
    tip = marks.snap(L["A"], np.array(t, float))
    return L, base, tip


def sil(name):
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    return d.load_sil(sp[name])[0]


def main():
    mode, name = sys.argv[1], sys.argv[2]
    t0 = time.time()
    L, base, tip = setup(name)
    pp, notes = unfold.build(L, base, tip, "attach")
    with Pool(4) as pool:
        if mode == "pc":
            S = sil(name)
            st, fr, dd = render.score_both(S, pp, pool)
            print(
                f"PC {name} strict {st['f1']:.3f} angle_free {fr['f1']:.3f} moved {dd} folds {len(pp['turns'])}"
            )
        elif mode == "hinge":
            cm = float(sys.argv[3])
            assert len(pp["turns"]) == 1, "hinge test only for one-fold plants"
            t_own, phi_own = pp["turns"][0], pp["phis"][0]
            pm, _ = unfold.build(L, base, tip, "attach", force=(pp["P"][t_own], cm))
            arc = np.concatenate(
                [[0], np.cumsum(np.hypot(*np.diff(pm["P"], axis=0).T))]
            )
            moved_cm = abs(arc[pm["turns"][0]] - arc[t_own]) / d.RES
            pm["phis"] = [
                phi_own
            ]  # keep the code's own fold angle; only the hinge moves
            S = sil(name)
            st, fr, dd = render.score_both(S, pm, pool)
            print(
                f"HINGE {name} moved {moved_cm:.1f} cm phi {np.degrees(phi_own):.0f} deg: strict {st['f1']:.3f} angle_free {fr['f1']:.3f} moved {dd}"
            )
        elif mode == "wrong":
            other = sys.argv[3]
            S = sil(other)
            st, fr, dd = render.score_both(S, pp, pool)
            print(
                f"WRONG {name} vs {other} silhouette: strict {st['f1']:.3f} angle_free {fr['f1']:.3f} moved {dd}"
            )
    print(f"  ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
