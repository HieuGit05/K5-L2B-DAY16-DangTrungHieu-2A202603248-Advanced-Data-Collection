"""Day 16 - Đề A: tìm ảnh có người nhỏ mà detector bỏ sót.

So sánh hai cách chọn K ảnh từ cùng một kho ứng viên (pool):
  - baseline : chọn ngẫu nhiên (seed cố định)
  - proposed : SAHI-disagreement — chạy YOLO trên cả ảnh và chạy lại theo lát cắt (SAHI);
               ảnh có nhiều người nhỏ mà SAHI thấy nhưng lần chạy thường không thấy được xếp trước.
               Bước chọn KHÔNG đọc nhãn của pool.

Các bước (chạy riêng hoặc `all`):
  split   chia 5.000 ảnh COCO val2017 thành dev / pool (không đọc nhãn)
  full    chạy YOLOv8n trên cả ảnh cho toàn bộ dev + pool, lưu cache
  sahi    chạy SAHI trên dev cho mọi cỡ lát trong lưới thử
  tune    chọn tham số trên dev (chỉ đọc nhãn dev)
  select  chạy SAHI trên pool với tham số đã chọn, chọn K ảnh cho mỗi cách, KHÓA danh sách
  verify  sau khi khóa mới mở nhãn pool để xác minh, ghi evidence/selected.csv và kết quả
  report  ghi data_manifest.csv và ảnh minh họa (chỉ ảnh được phép chia sẻ)

Ví dụ:  .venv\\Scripts\\python.exe run_experiment.py all
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "coco"
IMG_DIR = DATA / "val2017"
ANN_FILE = DATA / "annotations" / "instances_val2017.json"
MODEL_PATH = ROOT / "models" / "yolov8n.pt"
CACHE = ROOT / "outputs" / "cache"
EVID = ROOT / "evidence"
FIG_DIR = EVID / "figures"

CFG = {
    "seed": 16,            # seed cho chia tập và cho baseline ngẫu nhiên
    "n_dev": 1000,         # số ảnh dev; phần còn lại là pool
    "k": 50,               # số ảnh chọn cho mỗi cách
    "det_model": "yolov8n.pt",
    "det_imgsz": 640,
    "det_conf": 0.25,      # ngưỡng tin cậy của detector cần kiểm
    "iou_thr": 0.50,       # IoU để coi một người là đã được phát hiện
    "small_h": 32,         # người nhỏ = khung nhãn cao < 32 px
    "store_conf": 0.10,    # lưu dự đoán từ ngưỡng này để thử lưới
    "slice_overlap": 0.2,
}
GRID = {
    "slice": [256, 320],
    "sahi_conf": [0.10, 0.25],
    "cand_h": [32, 48],
    "score": ["count", "conf_sum"],
}
PERSON = 1  # category_id của person trong COCO

SHAREABLE_LICENSES = {4, 5, 7}  # CC BY, CC BY-SA, No known copyright restrictions


# ----------------------------------------------------------------------------- tiện ích
def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def jsave(obj, p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def sid(image_id: int) -> str:
    return f"coco-{image_id:012d}"


def iou_max(box, boxes) -> float:
    if len(boxes) == 0:
        return 0.0
    b = np.asarray(boxes, dtype=float)[:, :4]
    x1 = np.maximum(box[0], b[:, 0]); y1 = np.maximum(box[1], b[:, 1])
    x2 = np.minimum(box[2], b[:, 2]); y2 = np.minimum(box[3], b[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    a = (box[2] - box[0]) * (box[3] - box[1])
    ab = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return float((inter / (a + ab - inter + 1e-9)).max())


def load_meta() -> dict:
    """Chỉ lấy danh sách ảnh và giấy phép (KHÔNG lấy nhãn)."""
    p = CACHE / "images_meta.json"
    if not p.exists():
        d = jload(ANN_FILE)
        jsave({"images": d["images"], "licenses": d["licenses"]}, p)
    return jload(p)


def load_gt(image_ids) -> dict[int, list]:
    """Đọc nhãn person (không crowd) cho đúng các ảnh được phép xem."""
    ids = set(image_ids)
    d = jload(ANN_FILE)
    gt = {i: [] for i in ids}
    for a in d["annotations"]:
        if a["category_id"] == PERSON and a["image_id"] in ids and not a["iscrowd"]:
            x, y, w, h = a["bbox"]
            gt[a["image_id"]].append([x, y, x + w, y + h])
    return gt


def split_ids() -> tuple[list[int], list[int]]:
    s = jload(CACHE / "split.json")
    return s["dev"], s["pool"]


def det_boxes(full: dict, iid: int) -> list:
    return [b for b in full[str(iid)] if b[4] >= CFG["det_conf"]]


def failure_info(iid: int, full: dict, gt: dict) -> dict:
    """Lỗi mục tiêu: có >=1 người (không crowd) cao < small_h px không khớp dự đoán nào với IoU >= iou_thr."""
    preds = det_boxes(full, iid)
    small = [g for g in gt[iid] if (g[3] - g[1]) < CFG["small_h"]]
    missed = [g for g in small if iou_max(g, preds) < CFG["iou_thr"]]
    return {"n_person_gt": len(gt[iid]), "n_small_gt": len(small), "n_small_missed": len(missed),
            "failure": len(missed) > 0, "small": small, "missed": missed}


def new_candidates(iid: int, full: dict, sahi: dict, p: dict) -> list:
    preds = det_boxes(full, iid)
    cands = [b for b in sahi[str(iid)] if b[4] >= p["sahi_conf"] and (b[3] - b[1]) < p["cand_h"]]
    return [c for c in cands if iou_max(c, preds) < CFG["iou_thr"]]


def score_image(iid: int, full: dict, sahi: dict, p: dict) -> float:
    new = new_candidates(iid, full, sahi, p)
    return float(len(new)) if p["score"] == "count" else float(sum(c[4] for c in new))


def rank_proposed(ids, full, sahi, p, k):
    scored = [(score_image(i, full, sahi, p), i) for i in ids]
    scored.sort(key=lambda t: (-t[0], t[1]))
    return scored[:k]


# ----------------------------------------------------------------------------- các bước
def step_split() -> None:
    meta = load_meta()
    ids = sorted(im["id"] for im in meta["images"])
    rng = random.Random(CFG["seed"])
    rng.shuffle(ids)
    dev, pool = sorted(ids[: CFG["n_dev"]]), sorted(ids[CFG["n_dev"]:])
    jsave({"seed": CFG["seed"], "dev": dev, "pool": pool}, CACHE / "split.json")
    fname = {im["id"]: im["file_name"] for im in meta["images"]}
    rows = [{"sample_id": sid(i), "source_item_id": fname[i], "role": "dev"} for i in dev]
    rows += [{"sample_id": sid(i), "source_item_id": fname[i], "role": "pool"} for i in pool]
    EVID.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(EVID / "split.csv", index=False, encoding="utf-8")
    log(f"split: dev={len(dev)} pool={len(pool)} (seed={CFG['seed']}) -> evidence/split.csv")


def get_yolo():
    from ultralytics import YOLO
    MODEL_PATH.parent.mkdir(exist_ok=True)
    return YOLO(str(MODEL_PATH))


def device() -> str:
    import torch
    return "cuda:0" if torch.cuda.is_available() else "cpu"


def step_full() -> None:
    out = CACHE / "full_preds.json"
    if out.exists():
        log("full: đã có cache, bỏ qua"); return
    dev, pool = split_ids()
    meta = {im["id"]: im["file_name"] for im in load_meta()["images"]}
    ids = dev + pool
    model = get_yolo()
    res, t0, bs, dev_name = {}, time.time(), 16, device()
    for start in range(0, len(ids), bs):  # chia nhóm nhỏ: truyền cả list sẽ bị gộp thành 1 batch -> OOM
        chunk = ids[start:start + bs]
        rs = model.predict(source=[str(IMG_DIR / meta[i]) for i in chunk], imgsz=CFG["det_imgsz"],
                           conf=CFG["store_conf"], classes=[0], device=dev_name, verbose=False)
        for iid, r in zip(chunk, rs):
            b = r.boxes
            res[str(iid)] = [[*map(float, xy), float(c)] for xy, c in zip(b.xyxy.tolist(), b.conf.tolist())]
        if (start + bs) % 1008 < bs:
            log(f"full: {min(start + bs, len(ids))}/{len(ids)}")
    jsave(res, out)
    log(f"full: xong {len(ids)} ảnh trong {time.time() - t0:.0f}s")


def run_sahi(ids: list[int], slice_size: int, tag: str) -> dict:
    out = CACHE / f"sahi_{slice_size}_{tag}.json"
    if out.exists():
        return jload(out)
    from sahi import AutoDetectionModel
    from sahi.predict import get_sliced_prediction
    get_yolo()  # bảo đảm đã tải trọng số
    model = AutoDetectionModel.from_pretrained(
        model_type="ultralytics", model_path=str(MODEL_PATH),
        confidence_threshold=CFG["store_conf"], device=device())
    meta = {im["id"]: im["file_name"] for im in load_meta()["images"]}
    res, t0 = {}, time.time()
    for n, iid in enumerate(ids, 1):
        pr = get_sliced_prediction(
            str(IMG_DIR / meta[iid]), model, slice_height=slice_size, slice_width=slice_size,
            overlap_height_ratio=CFG["slice_overlap"], overlap_width_ratio=CFG["slice_overlap"],
            perform_standard_pred=False, postprocess_type="NMS", postprocess_match_metric="IOU",
            postprocess_match_threshold=0.5, verbose=0)
        res[str(iid)] = [[o.bbox.minx, o.bbox.miny, o.bbox.maxx, o.bbox.maxy, float(o.score.value)]
                         for o in pr.object_prediction_list if o.category.name == "person"]
        if n % 500 == 0:
            log(f"sahi[{slice_size}/{tag}]: {n}/{len(ids)}")
    jsave(res, out)
    log(f"sahi[{slice_size}/{tag}]: xong {len(ids)} ảnh trong {time.time() - t0:.0f}s")
    return res


def step_sahi_dev() -> None:
    dev, _ = split_ids()
    for s in GRID["slice"]:
        run_sahi(dev, s, "dev")


def step_tune() -> None:
    dev, _ = split_ids()
    full = jload(CACHE / "full_preds.json")
    gt = load_gt(dev)  # chỉ nhãn dev
    fail = {i: failure_info(i, full, gt)["failure"] for i in dev}
    prevalence = sum(fail.values()) / len(dev)
    rows = []
    for s, c, h, sc in itertools.product(*GRID.values()):
        sahi = run_sahi(dev, s, "dev")
        p = {"slice": s, "sahi_conf": c, "cand_h": h, "score": sc}
        top = rank_proposed(dev, full, sahi, p, CFG["k"])
        hits = sum(fail[i] for _, i in top)
        rows.append({**p, "k": CFG["k"], "hits": hits, "precision_at_k": hits / CFG["k"],
                     "n_scored_gt0": sum(score_image(i, full, sahi, p) > 0 for i in dev)})
    df = pd.DataFrame(rows)
    df["dev_prevalence"] = round(prevalence, 4)
    df.to_csv(EVID / "dev_tuning.csv", index=False, encoding="utf-8")
    best = df.sort_values("precision_at_k", ascending=False, kind="stable").iloc[0]
    chosen = {"slice": int(best["slice"]), "sahi_conf": float(best["sahi_conf"]),
              "cand_h": int(best["cand_h"]), "score": str(best["score"])}
    jsave(chosen, CACHE / "chosen_params.json")
    log(f"tune: tỷ lệ lỗi trên dev = {sum(fail.values())}/{len(dev)} = {prevalence:.1%}")
    log(f"tune: chọn {chosen} (dev precision@{CFG['k']} = {best['hits']}/{CFG['k']}) -> evidence/dev_tuning.csv")


def step_select() -> None:
    _, pool = split_ids()
    full = jload(CACHE / "full_preds.json")
    p = jload(CACHE / "chosen_params.json")
    sahi = run_sahi(pool, p["slice"], "pool")
    k = CFG["k"]
    baseline = random.Random(CFG["seed"]).sample(pool, k)
    proposed = rank_proposed(pool, full, sahi, p, k)
    lists = {"baseline": [sid(i) for i in baseline], "proposed": [sid(i) for _, i in proposed]}
    digest = hashlib.sha256(json.dumps(lists, sort_keys=True).encode()).hexdigest()
    locked = {
        "locked_at": dt.datetime.now().isoformat(timespec="seconds"),
        "note": "Danh sách được khóa TRƯỚC khi đọc nhãn pool. Bước verify kiểm lại sha256 này.",
        "config": CFG, "proposed_params": p, "pool_size": len(pool), "k": k,
        "proposed_scores": {sid(i): s for s, i in proposed},
        "lists": lists, "sha256": digest,
    }
    jsave(locked, EVID / "locked_selection.json")
    n_pos = sum(s > 0 for s, _ in proposed)
    log(f"select: khóa {k}+{k} ảnh, sha256={digest[:16]}…; proposed có {n_pos}/{k} ảnh điểm > 0")


def step_verify() -> None:
    locked = jload(EVID / "locked_selection.json")
    lists = locked["lists"]
    assert hashlib.sha256(json.dumps(lists, sort_keys=True).encode()).hexdigest() == locked["sha256"], \
        "Danh sách đã bị sửa sau khi khóa!"
    _, pool = split_ids()
    full = jload(CACHE / "full_preds.json")
    p = locked["proposed_params"]
    sahi = jload(CACHE / f"sahi_{p['slice']}_pool.json")
    gt = load_gt(pool)  # mở nhãn pool SAU khi đã khóa
    sel_rows, det_rows = [], []
    for method in ("baseline", "proposed"):
        for rank, s in enumerate(lists[method], 1):
            iid = int(s.split("-")[1])
            f = failure_info(iid, full, gt)
            sel_rows.append({"method": method, "rank": rank, "sample_id": s,
                             "verified": "true" if f["failure"] else "false",
                             "reference": "evidence/verification_details.csv"})
            det_rows.append({"method": method, "rank": rank, "sample_id": s,
                             "proposed_score": round(score_image(iid, full, sahi, p), 3),
                             "n_sahi_new_small": len(new_candidates(iid, full, sahi, p)),
                             "n_det_person": len(det_boxes(full, iid)),
                             "n_person_gt": f["n_person_gt"], "n_small_gt": f["n_small_gt"],
                             "n_small_missed": f["n_small_missed"],
                             "verified": "true" if f["failure"] else "false"})
    pd.DataFrame(sel_rows).to_csv(EVID / "selected.csv", index=False, encoding="utf-8")
    pd.DataFrame(det_rows).to_csv(EVID / "verification_details.csv", index=False, encoding="utf-8")

    pool_fail = sum(failure_info(i, full, gt)["failure"] for i in pool)
    k = locked["k"]
    hits = {m: sum(r["verified"] == "true" for r in sel_rows if r["method"] == m) for m in lists}
    rb, rp = hits["baseline"] / k, hits["proposed"] / k
    res = pd.DataFrame([
        {"method": "baseline", "name": "Chọn ngẫu nhiên (seed 16)", "hits": hits["baseline"], "k": k,
         "rate": round(rb, 4), "diff_pp_vs_baseline": 0.0},
        {"method": "proposed", "name": "SAHI-disagreement", "hits": hits["proposed"], "k": k,
         "rate": round(rp, 4), "diff_pp_vs_baseline": round((rp - rb) * 100, 1)},
        {"method": "pool_all", "name": "Toàn bộ pool (tham chiếu)", "hits": pool_fail, "k": len(pool),
         "rate": round(pool_fail / len(pool), 4), "diff_pp_vs_baseline": None},
    ])
    res.to_csv(EVID / "results.csv", index=False, encoding="utf-8")
    log(f"verify: baseline {hits['baseline']}/{k} = {rb:.0%} | proposed {hits['proposed']}/{k} = {rp:.0%} "
        f"| chênh {(rp - rb) * 100:+.0f} điểm % | cả pool {pool_fail}/{len(pool)} = {pool_fail / len(pool):.1%}")


def draw_figure(iid: int, fname: str, full, sahi, p, gt, title: str, out: Path) -> None:
    import cv2
    img = cv2.imread(str(IMG_DIR / fname))
    sc = 2.0 if img.shape[1] < 1000 else 1.0
    img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)

    def rect(b, color, t):
        cv2.rectangle(img, (int(b[0] * sc), int(b[1] * sc)), (int(b[2] * sc), int(b[3] * sc)), color, t)

    for b in det_boxes(full, iid):
        rect(b, (255, 128, 0), 2)                       # xanh dương: YOLO cả ảnh
    for b in new_candidates(iid, full, sahi, p):
        rect(b, (0, 220, 255), 2)                       # vàng: SAHI thấy thêm
    f = failure_info(iid, full, gt)
    missed = {tuple(m) for m in f["missed"]}
    for g in f["small"]:
        rect(g, (0, 0, 255) if tuple(g) in missed else (0, 200, 0), 2)  # đỏ: bỏ sót, xanh lá: đã bắt
    bar = np.full((70, img.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(bar, "red=GT small missed  green=GT small detected  blue=YOLO full-image  yellow=SAHI new",
                (8, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (60, 60, 60), 1)
    cv2.imwrite(str(out), np.vstack([bar, img]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def step_report() -> None:
    locked = jload(EVID / "locked_selection.json")
    meta = load_meta()
    images = {im["id"]: im for im in meta["images"]}
    lic = {l["id"]: l for l in meta["licenses"]}
    access = dt.date.fromtimestamp(ANN_FILE.stat().st_ctime).isoformat()
    today = dt.date.today().isoformat()
    det = pd.read_csv(EVID / "verification_details.csv")

    # --- ảnh minh họa: chỉ lấy ảnh có giấy phép cho phép chia sẻ bản chỉnh sửa
    full = jload(CACHE / "full_preds.json")
    p = locked["proposed_params"]
    sahi = jload(CACHE / f"sahi_{p['slice']}_pool.json")
    det["verified"] = det["verified"].astype(str).str.lower() == "true"
    det["iid"] = det["sample_id"].str.split("-").str[1].astype(int)
    det["shareable"] = det["iid"].map(lambda i: images[i]["license"] in SHAREABLE_LICENSES)
    ok = det[det["shareable"]]
    picks = []
    tp = ok[(ok.method == "proposed") & (ok.verified)].sort_values("n_small_missed", ascending=False)
    picks += [("proposed", "TP", r) for _, r in tp.head(2).iterrows()]
    fp = ok[(ok.method == "proposed") & (~ok.verified)].sort_values("rank")
    picks += [("proposed", "FP", r) for _, r in fp.head(2).iterrows()]
    bl = ok[(ok.method == "baseline") & (ok.verified)].sort_values("rank")
    picks += [("baseline", "TP", r) for _, r in bl.head(1).iterrows()]
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    gt = load_gt([r.iid for _, _, r in picks])
    credits, fig_ids = ["# Nguồn ảnh minh họa", "",
                        "Ảnh gốc từ COCO 2017 val (Flickr). Đã phóng to x2 và vẽ khung bao. "
                        "Nhãn COCO: CC BY 4.0.", ""], set()
    for n, (m, kind, r) in enumerate(picks, 1):
        iid = int(r.iid); im = images[iid]; L = lic[im["license"]]
        out = FIG_DIR / f"{n:02d}_{m}_{kind}_{sid(iid)}.jpg"
        title = f"{m} rank {int(r['rank'])} | {kind} | {sid(iid)} | missed small: {int(r.n_small_missed)}"
        draw_figure(iid, im["file_name"], full, sahi, p, gt, title, out)
        fig_ids.add(iid)
        credits.append(f"- `{out.name}`: {im['flickr_url']} — {L['name']} ({L['url']})")
    (FIG_DIR / "CREDITS.md").write_text("\n".join(credits) + "\n", encoding="utf-8")
    log(f"report: {len(picks)} ảnh minh họa -> evidence/figures/")

    # --- manifest: mỗi mẫu dùng trong bảng minh chứng một dòng
    rows = []
    for s in dict.fromkeys(locked["lists"]["baseline"] + locked["lists"]["proposed"]):
        iid = int(s.split("-")[1]); im = images[iid]; L = lic[im["license"]]
        rows.append({
            "sample_id": s, "source_name": "COCO 2017 (val2017)",
            "source_url": im["coco_url"], "source_version": "2017",
            "source_item_id": im["file_name"], "access_date": access,
            "license_ref": f"Ảnh: {L['name']} ({L['url']}); nhãn: CC BY 4.0 (https://cocodataset.org/#termsofuse)",
            "rights_status": "allowed", "approved_use": "lab-research-noncommercial",
            "rights_checked_on": today, "rights_checked_by": "Đặng Trung Hiếu",
            "share_allowed": "yes" if im["license"] in SHAREABLE_LICENSES else "review",
            "transformations": "resize x2 + vẽ khung bao (evidence/figures)" if iid in fig_ids else "none",
            "checksum": "sha256:" + hashlib.sha256((IMG_DIR / im["file_name"]).read_bytes()).hexdigest(),
            "role": "pool", "group_id": "unknown",
        })
    pd.DataFrame(rows).to_csv(ROOT / "data_manifest.csv", index=False, encoding="utf-8")
    log(f"report: data_manifest.csv có {len(rows)} dòng")


STEPS = {"split": step_split, "full": step_full, "sahi": step_sahi_dev, "tune": step_tune,
         "select": step_select, "verify": step_verify, "report": step_report}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=[*STEPS, "all"])
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for name in (STEPS if a.step == "all" else [a.step]):
        log(f"=== {name} ===")
        STEPS[name]()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
