# IPPR Assignment – Kidney Tumour Image Processing

Enhancement and segmentation of kidney tumours in CT slices from the
[KiTS23](https://github.com/neheller/kits23) dataset.

- **Phase 1:** image enhancement (anisotropic diffusion, median filter, histogram
  equalization, CLAHE, Butterworth low-pass, homomorphic filter), compared with PSNR and CNR.
- **Phase 2:** tumour segmentation inside an automatically found kidney region of interest.

## Setup

1. Install Python 3 (Tkinter comes with the standard Windows installer), then:

   ```bash
   pip install -r requirements.txt
   ```

2. Download the KiTS23 dataset by following the instructions in the
   [KiTS23 repository](https://github.com/neheller/kits23). The dataset is not included here.
   It should contain one folder per patient:

   ```
   dataset/
     case_00000/
       imaging.nii.gz
       segmentation.nii.gz
     case_00001/
     ...
   ```

3. Tell the code where the dataset is by setting the `KITS23_DATASET` environment variable:

   ```powershell
   # Windows PowerShell
   $env:KITS23_DATASET = "C:\path\to\kits23\dataset"
   ```

   ```bash
   # macOS / Linux
   export KITS23_DATASET=/path/to/kits23/dataset
   ```

## Running

```bash
python MainInterface.py
```

Opens the main interface: pick an image on the left to see every processing step for it.

## Files

| File | Purpose |
| --- | --- |
| `MainInterface.py` | Tkinter interface showing every step for a chosen image |
| `LoadDataAndNormalise.py` | Loads a CT slice and normalizes it to 8-bit |
| `Step2SelectSlices.py` | Chooses the training/test slices and writes `selected_slices.csv` |
| `Phase1.py` | Phase 1 enhancement algorithms and metrics |
| `Phase1Compare.py`, `Phase1Diagnosis.py` | Phase 1 comparisons and diagnostics |
| `Phase2.py` | Phase 2 tumour segmentation |
| `Phase2Compare.py`, `Phase2Diagnosis.py` | Phase 2 comparisons and diagnostics |
| `AutoROI.py`, `KidneyROI.py` | Automatic region-of-interest detection |
| `SurveyCNR.py` | Contrast-to-noise ratio survey across cases |
| `*.csv`, `*.png` | Saved results and figures |
