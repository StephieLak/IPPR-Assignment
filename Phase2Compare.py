"""
TUMOR B - PHASE 2 COMPARISON on the training images

Runs both segmentation methods on every training image, for each Phase 1 input and each
polarity ("darker" / "brighter"), and measures Dice and IoU against the ground truth.
The ground truth is used ONLY to measure. The result is written to phase2_comparison.csv.

Use TRAINING images to choose settings. Do not run "test" until the settings are final.

Needs: Phase1.py, Phase2.py, AutoROI.py, LoadDataAndNormalise.py
"""
import csv
import numpy as np

from LoadDataAndNormalise import list_images, load_image
from Phase1 import run_phase1
from AutoROI import find_roi
from KidneyROI import find_kidney_roi
import Phase2                      # we change Phase2.TUMOR_POLARITY from here

# ---------------- SETTINGS ----------------
IMAGES_TO_RUN = "train"            # "train", "test" or None (all). Keep "train" for now.
INPUTS = ["Anisotropic diffusion"]   # Phase 1 outputs to try (the input made little difference)
ROI_MODE = "kidney"                # "big" = AutoROI box, "kidney" = smaller KidneyROI region
POLARITIES = ["darker", "brighter"]
OUTPUT_CSV = f"phase2_comparison_{ROI_MODE}.csv"
TARGET = 0.75                      # the assignment's accuracy target (metric still to confirm)

rows = []
images = list_images(IMAGES_TO_RUN)

for n, info in enumerate(images, start=1):
    print(f"[{n}/{len(images)}] {info['image_id']}")
    data = load_image(info["case"], info["slice"])
    truth = data["tumor_gt"]                       # evaluation only
    enhanced_all = run_phase1(data["normalized"])  # all six Phase 1 results
    if ROI_MODE == "kidney":
        roi = find_kidney_roi(data["normalized"])["roi"]   # smaller ROI (image only)
    else:
        roi = find_roi(data["normalized"])["roi"]          # big automatic ROI (image only)
    tumor_in_roi = 100 * (truth & roi).sum() / max(truth.sum(), 1)   # evaluation only

    for input_name in INPUTS:
        for polarity in POLARITIES:
            Phase2.TUMOR_POLARITY = polarity       # the Phase 2 functions read this setting
            results = Phase2.segment(enhanced_all[input_name], roi)
            for method, mask in results.items():
                rows.append({
                    "image_id": info["image_id"], "set": info["set"],
                    "input": input_name, "polarity": polarity, "method": method,
                    "tumor_px": int(truth.sum()), "tumor_in_roi": round(float(tumor_in_roi), 1), "pred_px": int(mask.sum()),
                    "dice": round(float(Phase2.dice(mask, truth)), 4),
                    "iou": round(float(Phase2.iou(mask, truth)), 4),
                })

# ---------------- save every row ----------------
with open(OUTPUT_CSV, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
print(f"\nSaved {len(rows)} rows to {OUTPUT_CSV}")

# ---------------- summary: one line per input / polarity / method ----------------
def summary(chosen, title):
    """Mean Dice etc. for the chosen rows."""
    print(f"\n{title}")
    print(f"{'input':24s} {'polarity':9s} {'method':19s} {'meanDice':>8s} {'medDice':>8s} "
          f"{'meanIoU':>8s} {'Dice>=0.75':>10s}")
    for input_name in INPUTS:
        for polarity in POLARITIES:
            for method in ["Adaptive threshold", "Watershed"]:
                mine = [r for r in chosen if r["input"] == input_name
                        and r["polarity"] == polarity and r["method"] == method]
                if not mine:
                    continue
                d = np.array([r["dice"] for r in mine])
                i = np.array([r["iou"] for r in mine])
                print(f"{input_name:24s} {polarity:9s} {method:19s} {d.mean():8.2f} "
                      f"{np.median(d):8.2f} {i.mean():8.2f} {(d >= TARGET).sum():4d}/{len(d):<5d}")


summary(rows, f"ALL images, ROI = {ROI_MODE}")
# Same table, only for images where at least 90% of the tumour is inside the ROI:
# this shows how good the methods are when the ROI does not cut the tumour away.
covered = [r for r in rows if r["tumor_in_roi"] >= 90]
summary(covered, f"Only images with >= 90% of the tumour inside the ROI, ROI = {ROI_MODE}")