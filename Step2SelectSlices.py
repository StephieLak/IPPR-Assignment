"""
STEP 2 - Choose the images (hybrid plan) and look at them.   READ ONLY on the dataset.

What this script does
  1. Reads only the segmentation files of the chosen cases.
  2. Applies one fixed rule to pick the slices (the rule is written below).
  3. Saves the choice in selected_slices.csv.
  4. Reads ONLY those slices from the CT files and shows them with the
     ground-truth outline, so that you can check them with your own eyes.

The ground truth is used here ONLY to choose which slices are test/training
images. No enhancement or segmentation algorithm is run in this step.
The pictures are scaled for viewing only. This is NOT the normalization of
Phase 1 (that is Step 3), and no Hounsfield Units are used.
Nothing in the dataset is changed, renamed or moved.
"""
import csv
import os
import numpy as np
import nibabel as nib
import matplotlib.pyplot as plt
from pathlib import Path

# ---------- SETTINGS ----------
# Set the KITS23_DATASET environment variable to point at your own copy of the dataset.
DATASET_ROOT = Path(os.environ.get("KITS23_DATASET", r"C:\Users\steph\kits23\dataset"))
OUTPUT_FOLDER = Path(__file__).resolve().parent        # CSV and pictures are saved here

# Test images: one slice from each of these 10 cases (the middle usable slice).
# Case 42 was first replaced by 25, then 25 and 41 were replaced by 99 and 86 because Maneet's
# final list contains 25 and 41. Rule: the free case whose largest tumour is nearest to the old
# case's (25: 14,736 px -> 99: 5,268 px; 41: 1,823 px -> 86: 1,923 px).
TEST_CASES = [99, 40, 86, 45, 46, 51, 52, 55, 57, 59]

# Training images come from these 22 cases.
# Cases 22, 36, 38 were replaced by 49, 44, 29 because Abdul uses 22, 36 and 38.
TRAIN_CASES = [24, 26, 28, 29, 31, 32, 35, 44, 49, 61, 63, 66, 67, 68,
               73, 79, 84, 89, 91, 93, 95, 96]

# Cases used by the other members (every case may belong to ONE member only).
OTHER_MEMBERS = {
    "Abdul":  [12, 17, 18, 20, 21, 22, 36, 38, 16, 19, 23, 37],
    "Suhail": [0, 1, 2, 10, 11, 13, 14, 15, 3, 4, 6, 7, 9],
    "Maneet": [8, 25, 41, 42, 56, 114, 172, 178, 192, 465, 516, 519, 572, 582],   # his final list
}
TRAIN_IMAGES_WANTED = 40       # 22 cases -> 18 cases give 2 slices, 4 cases give 1 slice
                               # (the 4 cases with the FEWEST usable slices give only 1)

# Label numbers ASSUMED so far (still to be confirmed in the KiTS23 documentation).
LABEL_KIDNEY, LABEL_TUMOR, LABEL_CYST = 1, 2, 3

# A slice is "usable" when (same rule as Step 1d):
MIN_TUMOR_PIXELS = 500
MIN_ORGAN_PIXELS = 1000        # kidney + tumour only, cyst is NOT counted
MAX_CYST_FRACTION = 0.25       # cyst may be at most 25% of (kidney + tumour + cyst)


def load_case(number):
    """Return everything we need about one case, or raise a clear error."""
    folder = DATASET_ROOT / f"case_{number:05d}"
    image_file = sorted(folder.glob("imaging.nii*"))[0]
    seg_file = sorted(folder.glob("segmentation.nii*"))[0]
    scan, seg = nib.load(image_file), nib.load(seg_file)

    if scan.shape != seg.shape:
        raise ValueError(f"case {number}: image and segmentation shapes differ")
    codes = nib.aff2axcodes(scan.affine)
    axis = next((a for a, c in enumerate(codes) if c in ("S", "I")), None)
    if axis is None:
        raise ValueError(f"case {number}: cannot find the slice axis in {codes}")

    labels = np.moveaxis(np.asanyarray(seg.dataobj), axis, 0)
    tumor = (labels == LABEL_TUMOR).sum(axis=(1, 2))
    kidney = (labels == LABEL_KIDNEY).sum(axis=(1, 2))
    cyst = (labels == LABEL_CYST).sum(axis=(1, 2))
    organ = kidney + tumor
    cyst_share = cyst / np.maximum(organ + cyst, 1)
    usable = np.where((tumor >= MIN_TUMOR_PIXELS) & (organ >= MIN_ORGAN_PIXELS)
                      & (cyst_share <= MAX_CYST_FRACTION))[0]

    zooms = scan.header.get_zooms()[:3]
    return {
        "number": number, "scan": scan, "axis": axis, "usable": usable,
        "tumor": tumor, "kidney": kidney, "cyst": cyst,
        "gap": round(float(zooms[axis]), 2),
        "pixel_mm": round(float(np.mean([z for a, z in enumerate(zooms) if a != axis])), 3),
    }


def pick_by_position(usable, fractions):
    """Pick slices from the USABLE list at the given positions (0 = first, 1 = last)."""
    picks = []
    for f in fractions:
        index = int(round(f * (len(usable) - 1)))
        picks.append(int(usable[index]))
    return sorted(set(picks))


def read_slice(case, slice_index):
    """Read ONE slice of the CT and of the segmentation (not the whole volume)."""
    pick = [slice(None)] * 3
    pick[case["axis"]] = slice_index
    image = np.asarray(case["scan"].dataobj[tuple(pick)], dtype=np.float32)
    return image


def read_labels_slice(number, axis, slice_index):
    seg_file = sorted((DATASET_ROOT / f"case_{number:05d}").glob("segmentation.nii*"))[0]
    pick = [slice(None)] * 3
    pick[axis] = slice_index
    return np.asarray(nib.load(seg_file).dataobj[tuple(pick)])


def show_sheet(rows, cases, title, filename, columns=5):
    """One picture per image: CT (scaled for viewing) with the ground-truth outlines."""
    n = len(rows)
    n_rows = int(np.ceil(n / columns))
    fig, axes = plt.subplots(n_rows, columns, figsize=(3.2 * columns, 3.4 * n_rows))
    axes = np.atleast_1d(axes).ravel()
    for ax in axes:
        ax.axis("off")
    for ax, row in zip(axes, rows):
        case = cases[row["case"]]
        image = read_slice(case, row["slice"])
        labels = read_labels_slice(row["case"], case["axis"], row["slice"])
        # VIEWING ONLY: stretch between the 1st and 99th percentile of this slice.
        lo, hi = np.percentile(image, (1, 99))
        ax.imshow(np.clip((image - lo) / max(hi - lo, 1e-6), 0, 1), cmap="gray")
        ax.contour(labels == LABEL_KIDNEY, levels=[0.5], colors="cyan", linewidths=0.7)
        ax.contour(labels == LABEL_TUMOR, levels=[0.5], colors="lime", linewidths=0.9)
        ax.set_title(f"{row['image_id']}\ntumour {row['tumor_px']} px", fontsize=8)
    fig.suptitle(title + "   (green = tumour, cyan = kidney, ground truth, for checking only)",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(OUTPUT_FOLDER / filename, dpi=110)
    print(f"Picture saved: {OUTPUT_FOLDER / filename}")


def main():
    if not DATASET_ROOT.is_dir():
        print(f"Folder not found: {DATASET_ROOT}")
        return

    # ---------- make sure none of our cases belongs to another member ----------
    mine = TEST_CASES + TRAIN_CASES
    clashes = {name: sorted(set(mine) & set(cases_)) for name, cases_ in OTHER_MEMBERS.items()}
    print("Cases used twice inside my own lists :", sorted({c for c in mine if mine.count(c) > 1}))
    for name, shared in clashes.items():
        print(f"Cases shared with {name:<7}: {shared}")
    if any(clashes.values()) or len(mine) != len(set(mine)):
        print("STOP: fix the case lists above before continuing.")
        return
    print("No collisions.\n")

    # ---------- load the segmentation facts of every chosen case ----------
    cases = {}
    for number in TEST_CASES + TRAIN_CASES:
        cases[number] = load_case(number)
        print(f"checked case_{number:05d}: {len(cases[number]['usable'])} usable slices")

    rows = []

    def add(number, slice_index, role):
        c = cases[number]
        rows.append({
            "image_id": f"case{number:05d}_z{slice_index:03d}",
            "set": role, "case": number, "slice": slice_index,
            "slice_axis": c["axis"], "slice_gap_mm": c["gap"], "pixel_mm": c["pixel_mm"],
            "tumor_px": int(c["tumor"][slice_index]), "kidney_px": int(c["kidney"][slice_index]),
            "cyst_px": int(c["cyst"][slice_index]), "usable_in_case": len(c["usable"]),
        })

    # ---------- TEST: the middle usable slice of each test case ----------
    for number in TEST_CASES:
        for s in pick_by_position(cases[number]["usable"], [0.5]):
            add(number, s, "test")

    # ---------- TRAIN: 2 slices (25% and 75% of the usable list), or 1 for the
    #            cases with the fewest usable slices, until we reach the wanted number ----------
    n_single = max(0, 2 * len(TRAIN_CASES) - TRAIN_IMAGES_WANTED)
    by_few = sorted(TRAIN_CASES, key=lambda n: (len(cases[n]["usable"]), n))
    single_cases = set(by_few[:n_single])
    for number in TRAIN_CASES:
        fractions = [0.5] if number in single_cases else [0.25, 0.75]
        for s in pick_by_position(cases[number]["usable"], fractions):
            add(number, s, "train")

    # ---------- table ----------
    print("\n" + "=" * 100)
    print(f"{'image_id':<18}{'set':<7}{'gap':>5}{'pix mm':>8}{'tumour':>8}{'kidney':>8}"
          f"{'cyst':>7}{'usable in case':>16}")
    print("-" * 100)
    for r in rows:
        print(f"{r['image_id']:<18}{r['set']:<7}{r['slice_gap_mm']:>5}{r['pixel_mm']:>8}"
              f"{r['tumor_px']:>8}{r['kidney_px']:>8}{r['cyst_px']:>7}{r['usable_in_case']:>16}")
    print("=" * 100)
    n_test = sum(r["set"] == "test" for r in rows)
    n_train = sum(r["set"] == "train" for r in rows)
    print(f"Test images : {n_test} from {len({r['case'] for r in rows if r['set'] == 'test'})} cases")
    print(f"Train images: {n_train} from {len({r['case'] for r in rows if r['set'] == 'train'})} cases")
    print(f"Cases in BOTH sets (must be empty): "
          f"{sorted(set(TEST_CASES) & set(TRAIN_CASES))}")
    print(f"Cases that got only 1 training slice: {sorted(single_cases)}")

    # ---------- save the table ----------
    csv_path = OUTPUT_FOLDER / "selected_slices.csv"
    try:
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Table saved: {csv_path}")
    except PermissionError:
        print(f"Could not save {csv_path.name}: close it in Excel and run again.")

    # ---------- look at the images ----------
    show_sheet([r for r in rows if r["set"] == "test"], cases, "TEST images", "selected_test.png")
    show_sheet([r for r in rows if r["set"] == "train"], cases, "TRAINING images",
               "selected_train.png", columns=8)
    plt.show()


if __name__ == "__main__":
    main()