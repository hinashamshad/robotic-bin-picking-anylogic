#!/usr/bin/env python3
"""
Standalone generator for the 500-item synthetic dataset (paper Section 3.2).

It is a line-by-line port of BinPickingCore.DatasetGenerator.generate() and includes an
exact re-implementation of java.util.Random, so for the same seed it writes the same CSV
as the Java kernel inside the AnyLogic model (verified for the shipped seed; see
documentation/Validation_Report.md).

Usage:
    python generate_dataset.py --seed 2026 --out ../data/synthetic_items_500.csv
    python generate_dataset.py --seed 7 --n 500 --share 0.6 0.2 0.2 --denominator 30

The dataset is a SYNTHETIC APPROXIMATION built from the published summary statistics; it is
not the authors' original dataset, which was not published.
"""
import argparse
import math

# ---------------------------------------------------------------- java.util.Random
class JavaRandom:
    MULT = 0x5DEECE66D
    ADD = 0xB
    MASK = (1 << 48) - 1

    def __init__(self, seed):
        self.seed = (seed ^ self.MULT) & self.MASK
        self._next_gaussian = None

    def _next(self, bits):
        self.seed = (self.seed * self.MULT + self.ADD) & self.MASK
        r = self.seed >> (48 - bits)
        if r >= (1 << 31):  # (int) cast in Java: only matters for 32-bit draws
            r -= 1 << 32
        return r

    def next_int(self, bound):
        if bound <= 0:
            raise ValueError("bound must be positive")
        r = self._next(31)
        m = bound - 1
        if (bound & m) == 0:
            return (bound * r) >> 31
        u = r
        while True:
            r = u % bound
            if u - r + m < (1 << 31):
                return r
            u = self._next(31)

    def next_double(self):
        return ((self._next(26) << 27) + self._next(27)) * (1.0 / (1 << 53))

    def next_gaussian(self):
        if self._next_gaussian is not None:
            g, self._next_gaussian = self._next_gaussian, None
            return g
        while True:
            v1 = 2 * self.next_double() - 1
            v2 = 2 * self.next_double() - 1
            s = v1 * v1 + v2 * v2
            if 0 < s < 1:
                break
        mult = math.sqrt(-2 * math.log(s) / s)
        self._next_gaussian = v2 * mult
        return v1 * mult


# ---------------------------------------------------------------- parameters (data/detection_parameters.csv)
GRIPPERS = ["2F", "SG", "VAC"]
MODES = ["FAST", "NORMAL", "SLOW"]
OCC = ["1/3", "2/3", "3/3"]
TIME_MEAN = [[3.25, 4.05, 6.34], [2.45, 3.02, 4.59], [3.72, 4.62, 7.21]]
TIME_SD = [[0.70, 0.84, 1.26], [0.32, 0.38, 0.48], [0.56, 0.64, 0.87]]
COUNT_MEAN = [[2.6, 3.10, 3.4], [4.2, 6.14, 8.0], [12.6, 12.87, 13.1]]
COUNT_SD = [[2.24, 2.32, 2.37], [2.22, 2.18, 2.05], [7.08, 7.42, 7.54]]
OCC_FACTOR = [0.90, 1.00, 1.10]
OCC_PROB = [1 / 3, 1 / 3, 1 / 3]
MIN_DET = 0.1
COMBINATIONS = [[[0], [1], [2]], [[0, 1], [0, 2], [1, 2]], [[0, 1, 2]]]


def clamp01(v):
    return 0.0 if v < 0 else (1.0 if v > 1 else v)


def quotas(n, share):
    s = sum(share)
    q, rem = [], []
    for c in range(3):
        e = n * share[c] / s
        q.append(math.floor(e))
        rem.append(e - math.floor(e))
    used = sum(q)
    while used < n:
        best = 0
        for c in range(1, 3):
            if rem[c] > rem[best] + 1e-12:
                best = c
        q[best] += 1
        rem[best] = -1
        used += 1
    return q


def sample_index(u, p):
    s = sum(p)
    acc = 0.0
    for i, v in enumerate(p):
        acc += v / s
        if u < acc:
            return i
    return len(p) - 1


def sample_time(r, g, m, occ):
    f = OCC_FACTOR[occ]
    mu, sd = TIME_MEAN[g][m] * f, TIME_SD[g][m] * f
    for _ in range(1000):
        t = mu + sd * r.next_gaussian()
        if t >= MIN_DET:
            return t
    return max(MIN_DET, mu)


def f4(v):
    return "" if v is None else "%.4f" % v


def generate(n, seed, share, denominator):
    r = JavaRandom(seed)
    q = quotas(n, share)
    category = [c for c in range(3) for _ in range(q[c])]
    for i in range(n - 1, 0, -1):
        j = r.next_int(i + 1)
        category[i], category[j] = category[j], category[i]
    rows = []
    for i in range(n):
        combos = COMBINATIONS[category[i]]
        chosen = combos[r.next_int(len(combos))]
        occ = sample_index(r.next_double(), OCC_PROB)
        rec = {"compat": [g in chosen for g in range(3)], "occ": occ, "mode": [None] * 3, "time": [None] * 3,
               "succ": [[None] * 3 for _ in range(3)], "assigned": [None] * 3}
        for g in range(3):
            if not rec["compat"][g]:
                continue
            for m in range(3):
                p_mean = clamp01(COUNT_MEAN[g][m] / denominator)
                p_sd = COUNT_SD[g][m] / denominator
                rec["succ"][g][m] = clamp01(p_mean + p_sd * r.next_gaussian())
            mode = 2
            for m in range(2):
                if r.next_double() < rec["succ"][g][m]:
                    mode = m
                    break
            rec["mode"][g] = mode
            rec["assigned"][g] = rec["succ"][g][mode]
            rec["time"][g] = sample_time(r, g, mode, occ)
        rows.append(rec)
    return rows


def to_csv(rows):
    head = ["item_id", "sku_id", "n_compatible", "compatible_grippers", "occupancy_level"]
    for c in GRIPPERS:
        head += ["compat_" + c, "mode_" + c, "detection_time_s_" + c, "success_fast_" + c, "success_normal_" + c,
                 "success_slow_" + c, "assigned_success_" + c]
    head.append("fastest_gripper")
    out = [",".join(head)]
    for i, rec in enumerate(rows):
        comp = [GRIPPERS[g] for g in range(3) if rec["compat"][g]]
        f = [str(i + 1), "SKU-%04d" % (i + 1), str(len(comp)), "|".join(comp), OCC[rec["occ"]]]
        for g in range(3):
            c = rec["compat"][g]
            f += ["1" if c else "0", MODES[rec["mode"][g]] if c else "", f4(rec["time"][g]) if c else ""]
            f += [f4(rec["succ"][g][m]) if c else "" for m in range(3)]
            f.append(f4(rec["assigned"][g]) if c else "")
        best = None
        for g in range(3):
            if rec["compat"][g] and (best is None or rec["time"][g] < rec["time"][best]):
                best = g
        f.append(GRIPPERS[best])
        out.append(",".join(f))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--share", type=float, nargs=3, default=[1 / 3, 1 / 3, 1 / 3],
                    help="share of items compatible with 1, 2, 3 grippers")
    ap.add_argument("--denominator", type=float, default=20.0,
                    help="ASSUMPTION: items per tote used to turn detection counts into probabilities")
    ap.add_argument("--out", default="synthetic_items_500.csv")
    a = ap.parse_args()
    rows = generate(a.n, a.seed, a.share, a.denominator)
    with open(a.out, "w", newline="\n") as fh:
        fh.write(to_csv(rows))
    print("wrote", a.out, "with", len(rows), "items")
