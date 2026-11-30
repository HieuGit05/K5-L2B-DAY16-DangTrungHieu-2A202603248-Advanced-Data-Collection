"""Kiểm tra chéo các tệp minh chứng của Đề A mà KHÔNG cần dữ liệu COCO, GPU hay thư viện ngoài.

Script chỉ đọc những gì đã có trong repo (evidence/, data_manifest.csv, README.md) và đối chiếu:
  1. sha256 của danh sách đã khóa
  2. tập dev/pool và việc mọi ảnh được chọn đều thuộc pool
  3. selected.csv <-> locked_selection.json <-> verification_details.csv
  4. thứ tự xếp hạng của cách đề xuất và cách cắt hòa điểm ở ngưỡng top-K
  5. results.csv và các con số báo cáo trong README (tỷ lệ, chênh lệch, khoảng tin cậy, p-value)
  6. cấu hình chọn trên dev (dev_tuning.csv)
  7. data_manifest.csv: quyền sử dụng, checksum, biến đổi
  8. ảnh minh họa: tên tệp khớp kết quả xác minh, có giấy phép chia sẻ và có trong CREDITS.md

Chạy:  python verify_evidence.py      (trả mã thoát 1 nếu có mục FAIL)
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVID = ROOT / "evidence"
SHAREABLE = ("Attribution License", "Attribution-ShareAlike License", "No known copyright restrictions")

results: list[tuple[bool, str]] = []


def check(ok: bool, msg: str) -> bool:
    results.append((bool(ok), msg))
    print(f"[{'PASS' if ok else 'FAIL'}] {msg}")
    return bool(ok)


def read_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:  # chịu được BOM nếu CSV từng mở bằng Excel
        return list(csv.DictReader(f))


def iid(sample_id: str) -> int:
    return int(sample_id.split("-")[1])


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def hypergeom_sf(k: int, N: int, K: int, n: int) -> float:
    """P(X >= k) với X ~ Hypergeometric(N tổng, K thành công, n rút)."""
    return sum(math.comb(K, x) * math.comb(N - K, n - x) for x in range(k, min(K, n) + 1)) / math.comb(N, n)


def main() -> int:
    locked = json.loads((EVID / "locked_selection.json").read_text(encoding="utf-8"))
    lists, k = locked["lists"], locked["k"]
    sel = read_csv(EVID / "selected.csv")
    det = read_csv(EVID / "verification_details.csv")
    split = read_csv(EVID / "split.csv")
    res = {r["method"]: r for r in read_csv(EVID / "results.csv")}
    tune = read_csv(EVID / "dev_tuning.csv")
    man = read_csv(ROOT / "data_manifest.csv")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    print("== 1. Danh sách đã khóa")
    digest = hashlib.sha256(json.dumps(lists, sort_keys=True).encode()).hexdigest()
    check(digest == locked["sha256"], f"sha256 khớp ({digest[:8]}…{digest[-5:]})")
    check(f"{digest[:8]}…{digest[-5:]}" in readme, "README trích đúng sha256 rút gọn")
    check(locked["locked_at"].replace("T", " ") in readme, f"README ghi đúng thời điểm khóa {locked['locked_at']}")

    print("== 2. Chia tập")
    role = {r["sample_id"]: r["role"] for r in split}
    n_dev = sum(v == "dev" for v in role.values())
    n_pool = sum(v == "pool" for v in role.values())
    check(len(role) == len(split) == 5000, "split.csv có 5.000 ảnh, không trùng")
    check((n_dev, n_pool) == (1000, 4000), f"dev={n_dev}, pool={n_pool}")
    chosen = lists["baseline"] + lists["proposed"]
    check(all(role.get(s) == "pool" for s in chosen), "100 ảnh được chọn đều thuộc pool")
    overlap = set(lists["baseline"]) & set(lists["proposed"])
    print(f"   (thông tin) số ảnh trùng giữa hai cách: {len(overlap)}")

    print("== 3. selected.csv / verification_details.csv")
    det_by = {(r["method"], r["sample_id"]): r for r in det}
    for m in ("baseline", "proposed"):
        rows = [r for r in sel if r["method"] == m]
        check([r["sample_id"] for r in rows] == lists[m], f"{m}: thứ tự sample_id trùng danh sách đã khóa")
        check([int(r["rank"]) for r in rows] == list(range(1, k + 1)), f"{m}: rank chạy 1..{k}")
    check(len(det_by) == len(det) == len(sel) == 2 * k, "verification_details.csv có đủ 100 dòng tương ứng")
    check(all(det_by[(r["method"], r["sample_id"])]["verified"] == r["verified"] for r in sel),
          "cột verified của hai tệp trùng nhau")
    check(all((r["verified"] == "true") == (int(r["n_small_missed"]) > 0) for r in det),
          "verified=true đúng khi và chỉ khi n_small_missed > 0")
    check(all(int(r["n_small_missed"]) <= int(r["n_small_gt"]) <= int(r["n_person_gt"]) for r in det),
          "n_small_missed <= n_small_gt <= n_person_gt")

    print("== 4. Xếp hạng của cách đề xuất")
    prop = [r for r in det if r["method"] == "proposed"]
    check(all(float(r["proposed_score"]) == locked["proposed_scores"][r["sample_id"]] for r in prop),
          "điểm trong verification_details trùng điểm lúc khóa")
    keys = [(-float(r["proposed_score"]), iid(r["sample_id"])) for r in prop]
    check(keys == sorted(keys), "sắp xếp theo (điểm giảm dần, image_id tăng dần)")
    cut = min(locked["proposed_scores"].values())
    last_tied = max(iid(s) for s, v in locked["proposed_scores"].items() if v == cut)
    bad = [r["sample_id"] for r in det if r["method"] == "baseline"
           and (float(r["proposed_score"]) > cut
                or (float(r["proposed_score"]) == cut and iid(r["sample_id"]) < last_tied))]
    check(not bad, f"không ảnh baseline nào lẽ ra phải lọt top-{k} đề xuất (ngưỡng điểm {cut:g})"
          + (f": {bad}" if bad else ""))

    print("== 5. Kết quả")
    hits = {m: sum(r["verified"] == "true" for r in sel if r["method"] == m) for m in lists}
    for m in lists:
        check(int(res[m]["hits"]) == hits[m] and int(res[m]["k"]) == k
              and abs(float(res[m]["rate"]) - hits[m] / k) < 1e-9,
              f"results.csv {m}: {hits[m]}/{k} = {hits[m] / k:.0%}")
    diff = (hits["proposed"] - hits["baseline"]) * 100 / k
    check(abs(float(res["proposed"]["diff_pp_vs_baseline"]) - diff) < 1e-9, f"chênh lệch {diff:+.0f} điểm %")
    pool_hits, pool_n = int(res["pool_all"]["hits"]), int(res["pool_all"]["k"])
    check(pool_n == n_pool, f"tham chiếu cả pool: {pool_hits}/{pool_n} = {pool_hits / pool_n:.2%}")
    for m in lists:
        lo, hi = wilson(hits[m], k)
        txt = f"{lo * 100:.1f}% – {hi * 100:.1f}%".replace(".", ",")
        check(txt in readme, f"README ghi đúng khoảng Wilson của {m}: {txt}")
    p_fisher = hypergeom_sf(hits["proposed"], 2 * k, hits["proposed"] + hits["baseline"], k)
    check(f"{p_fisher:.1e}".startswith("3.3e-09"), f"Fisher một phía p = {p_fisher:.2e}")
    buckets = [(1, 10), (11, 25), (26, 50)]
    for lo, hi in buckets:
        b = [r for r in prop if lo <= int(r["rank"]) <= hi]
        h = sum(r["verified"] == "true" for r in b)
        check(f"{h}/{len(b)}" in readme, f"README: hạng {lo}–{hi} đúng {h}/{len(b)}")
    fp_ranks = [int(r["rank"]) for r in prop if r["verified"] == "false"]
    check(", ".join(map(str, fp_ranks)) in readme, f"README liệt kê đúng hạng các ca sai: {fp_ranks}")
    p_lucky = hypergeom_sf(hits["baseline"], pool_n, pool_hits, k)
    print(f"   (thông tin) kỳ vọng baseline = {k * pool_hits / pool_n:.2f}/{k}; "
          f"P(baseline >= {hits['baseline']}) = {p_lucky:.2%}")
    bl = [r for r in det if r["method"] == "baseline"]
    pos = [r for r in bl if float(r["proposed_score"]) > 0]
    zero = [r for r in bl if float(r["proposed_score"]) == 0]
    print(f"   (thông tin) trong 50 ảnh ngẫu nhiên: điểm > 0 có lỗi "
          f"{sum(r['verified'] == 'true' for r in pos)}/{len(pos)}, điểm = 0 có lỗi "
          f"{sum(r['verified'] == 'true' for r in zero)}/{len(zero)}")

    print("== 6. Chọn tham số trên dev")
    best = max(tune, key=lambda r: float(r["precision_at_k"]))  # max() giữ dòng đầu tiên khi bằng nhau
    params = locked["proposed_params"]
    check((int(best["slice"]), float(best["sahi_conf"]), int(best["cand_h"]), best["score"])
          == (params["slice"], params["sahi_conf"], params["cand_h"], params["score"]),
          f"cấu hình tốt nhất trên dev trùng cấu hình đã khóa {params}")
    check(f"{best['hits']}/{k}" in readme, f"README ghi đúng kết quả dev {best['hits']}/{k}")

    print("== 7. data_manifest.csv")
    ms = {r["sample_id"]: r for r in man}
    check(len(ms) == len(man) and set(ms) == set(chosen), "manifest có đúng 100 ảnh đã chọn, không trùng")
    check(all(r["role"] == "pool" and r["rights_status"] == "allowed" for r in man), "role=pool, rights_status=allowed")
    check(all(re.fullmatch(r"sha256:[0-9a-f]{64}", r["checksum"]) for r in man), "checksum đúng định dạng sha256")
    wrong = [s for s, r in ms.items()
             if (r["share_allowed"] == "yes") != r["license_ref"].split(": ", 1)[1].startswith(SHAREABLE)]
    check(not wrong, "share_allowed=yes đúng với ảnh CC BY / CC BY-SA / No known copyright" + (f": {wrong}" if wrong else ""))

    print("== 8. Ảnh minh họa")
    credits = (EVID / "figures" / "CREDITS.md").read_text(encoding="utf-8")
    figs = sorted((EVID / "figures").glob("*.jpg"))
    check(len(figs) >= 3, f"có {len(figs)} ảnh minh họa (yêu cầu >= 3)")
    transformed = {s for s, r in ms.items() if r["transformations"] != "none"}
    fig_ids = set()
    for f in figs:
        mt = re.fullmatch(r"\d{2}_(baseline|proposed)_(TP|FP)_(coco-\d{12})", f.stem)
        if not check(mt is not None, f"{f.name}: tên tệp đúng mẫu"):
            continue
        m, kind, s = mt.groups()
        fig_ids.add(s)
        r = det_by.get((m, s))
        check(r is not None and (r["verified"] == "true") == (kind == "TP"),
              f"{f.name}: nhãn {kind} khớp verified={r and r['verified']} (hạng {r and r['rank']})")
        lic = ms[s]["license_ref"].split(": ", 1)[1].split(";")[0]
        check(ms[s]["share_allowed"] == "yes" and f.name in credits and lic.split(" (")[0] in credits,
              f"{f.name}: được phép chia sẻ và CREDITS.md ghi đúng giấy phép")
    check(transformed == fig_ids, "cột transformations chỉ ghi biến đổi cho đúng các ảnh minh họa")

    n_fail = sum(not ok for ok, _ in results)
    print(f"\nTổng: {len(results) - n_fail}/{len(results)} PASS" + (f", {n_fail} FAIL" if n_fail else ""))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
