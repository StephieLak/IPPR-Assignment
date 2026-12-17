# Tumour B Phase 2 hand-over. Training only; the test images are not run.

## Training result (40 images, 14 patients, design B)
| Method | Train mean Dice | Images >= 0.75 | 4-6k px | 6-10k px | 10k+ px |
|---|---|---|---|---|---|
| 1. Gradient pieces + marker watershed | 0.782 | 23 of 40 | 0.76 | 0.83 | 0.77 |
| 2. Adaptive threshold, morphology before and after | 0.651 | 18 of 40 | 0.73 | 0.68 | 0.58 |
Her original watershed on the same 40 images: 0.394. Method 1 is above the 0.75 target by 0.032; method 2 is 0.099 below.
Per patient (method 1 / method 2): 24 .97/.51, 26 .88/.78, 28 .73/.58, 29 .57/.53, 30 .64/.53, 47 .76/.84, 67 .66/.61, 70 .90/.81, 73 .96/.93, 78 .65/.71, 79 .47/.00, 90 .94/.90, 92 .96/.96, 102 .97/.60.
Weak spots: patient 79 (dark tumour, rim), 29, 30, 67, 78. Settings were tuned on these 14 patients, neighbouring slices behave alike: expect test to be lower.

## Image selection rule (same for train and test, fixed before any Dice was computed)
For each patient take slices where: tumour >= 4,000 px, organ (kidney+tumour) >= 1,000 px, cyst <= 25% of organ+cyst (her existing rules).
Take the biggest-tumour slice first, then the next biggest that is at least 5 mm away, up to 3 slices per patient.
Cases of the other teammates and patients 172 and 519 are never used. Train and test use different patients.
The 4,000 px limit is fixed and is the same for train and test patients.

## Train (40 images)
- case 24: slices 37 38 39 (tumour px 6348 6518 6404)
- case 26: slices 180 183 185 (tumour px 4726 4856 4617)
- case 28: slices 30 31 32 (tumour px 7736 8059 7750)
- case 29: slices 78 79 80 (tumour px 4176 4292 4161)
- case 67: slices 192 200 205 (tumour px 20600 20510 20337)
- case 73: slices 84 85 86 (tumour px 8150 8179 7971)
- case 79: slices 62 63 64 (tumour px 14717 14698 14875)
- case 30: slices 19 20 21 (tumour px 26983 26813 26982)
- case 47: slices 82 84 85 (tumour px 4434 4687 4477)
- case 70: slices 31 32 33 (tumour px 11862 11630 11163)
- case 78: slices 197 205 210 (tumour px 8197 8519 8258)
- case 90: slices 48 (tumour px 4447)
- case 92: slices 29 30 31 (tumour px 13841 14302 14207)
- case 102: slices 143 149 154 (tumour px 11950 12039 11590)
Patients 24, 26, 28, 29, 67, 73, 79 are from her original train list; 30, 47, 70, 78, 90, 92, 102 are new.
Her original train patients dropped, because their biggest tumour slice is under 4,000 px: 31 (872), 32 (848), 35 (1000), 44 (3488), 49 (681), 61 (3111), 63 (579), 66 (2116), 68 (1651), 84 (2772), 89 (2886), 91 (1548), 93 (1022), 95 (2149), 96 (766).

## Test (10 images, run once by the team)
- case 99: slices 27 28 29 (tumour px 5036 5268 5070)
- case 55: slices 24 25 26 (tumour px 8364 8482 8331)
- case 88: slices 47 50 52 (tumour px 21751 22254 21818)
- case 107: slices 29 (tumour px 11445)
99 and 55 are from her original test list; 88 and 107 are new (107 has only one slice that passes).
Her original test patients dropped (biggest tumour slice under 4,000 px): 40 (853), 86 (1923), 45 (3131), 46 (1694), 51 (1311), 52 (933), 57 (3769), 59 (1600).

## Which steps are hers, which are new, and which teammate algorithm each is NOT
Hers (base, kept): normalisation; Phase 1 anisotropic diffusion; AutoROI window and spine position; adaptive thresholding (method 2); watershed (method 1); her morphological gradient (dilation - erosion, 3x3 ellipse); her cleanup after segmenting (opening, hole fill, biggest blob).
New: fat cut = percentile of the ROI grey levels (darkest 15%); gradient cut into pieces; choosing a piece by position beside the spine and area x solidity x (1 - eccentricity); markers for the watershed taken from the chosen piece (core of its distance map, background far outside).
Not used: KidneyROI, the darker/brighter polarity setting, any HU.
Each step was checked so that it is not another member's algorithm (the group's list of methods). Her own steps must be explained as different in the report.

## What changed versus her Phase 2 (and why)
1. Soft tissue = ROI pixels above the darkest 15% (percentile). Her old global Otsu level sat above big dark tumours (patients 79, 102), so they were thrown away.
2. The soft tissue is cut where her morphological gradient is strong (above the 60th percentile) into pieces. A tumour is a big smooth round lump.
3. One piece is chosen by position (beside the spine) and by area x solidity x (1 - eccentricity).
4. Opening radius 7 separates a tumour from muscle, bowel or liver it touches.
5. Watershed is still used, but on the gradient image with markers from the chosen piece, not on intensity with Otsu markers. Her cleanup after it is kept.
6. Method 2 keeps her adaptive threshold idea: a pixel counts if it is brighter than its local Gaussian mean (+C). Large block (301) because a tumour is about 100 px wide; her block 31 only sees edges inside it.

## Each method as: before / method / after
Method 1 (gradient pieces + watershed)
- Before: normalisation, Phase 1 anisotropic diffusion, AutoROI window, Gaussian blur (sigma 1.5), soft tissue = ROI above the darkest 15%, her morphological gradient, soft tissue cut where the gradient is above its 60th percentile, then morphology: opening of those pieces with a disk of radius 7 (this is before the watershed).
- Method: choose one piece (beside the spine, best area x solidity x (1 - eccentricity)), markers from it, marker-controlled watershed on the gradient image.
- After: her cleanup: opening (disk 3), fill holes, keep the biggest blob.
Method 2 (adaptive threshold)
- Before: normalisation, Phase 1 anisotropic diffusion, AutoROI window, Gaussian blur, soft tissue (same percentile cut), then morphology: opening of the soft-tissue mask with a disk of radius 2.
- Method: her adaptive threshold: pixel brighter than (Gaussian local mean, block 301, + C = -3).
- After: opening (disk 11), choose the round piece beside the spine (same rule as method 1), fill holes.
The opening before the threshold changes the training Dice by 0.000 (list: none, opening 2 / 4 / 6, closing 2 / 4 / 6 -> 0.651 for none and for opening 2, 4, 6; 0.650 / 0.630 / 0.628 for closing). It is kept only because the lecturer asks for morphology before and after; it does not help. The smallest radius, 2, is used.

## How the settings were chosen (training only, one change at a time, lists fixed beforehand, train Dice)
Fat cut for both methods: percentile 10 / 15 / 20 / 30 / 40, k-means, histogram valley were compared earlier; 15 chosen. (k-means with 3 classes minimises the same thing as Multi-Otsu, so it was not used.)
Method 1 after replacing Sobel by her morphological gradient, in this order: gradient size 3 / 5 / 7 -> 3 (0.749 / 0.695 / 0.675); edge percentile 60 / 70 / 80 -> 60 (0.773 / 0.749 / 0.615); opening radius 5 / 7 / 9 -> 7 (0.759 / 0.773 / 0.723); marker distance 4 / 8 / 12 -> 12 (0.759 / 0.773 / 0.782).
Costs of the 60th percentile: patient 78 falls 0.80 -> 0.63 and patient 26 0.94 -> 0.84, while 29 (+0.28), 79 (+0.21), 28 and 24 rise. Marker distance 12 over 8 is a small gain (+0.009).
Method 2: opening 9 / 11 / 13 -> 11; block 201 / 301 / 401 -> 301; C -6 / -3 / 0 -> -3; brighter (0.496) vs darker (0.190) -> brighter.

## Tried and not kept (earlier rounds, with the older edge image)
Bigger opening on the final mask only: no effect. Fill holes in each piece: no effect. Pooling pieces from several opening sizes: worse. Marker distance proportional to piece size: noise-level.
Ideas not tried: refuse a piece that mixes two organs (liver + tumour) using an intensity-spread test; more training patients.

## How to run
Same folder as her LoadDataAndNormalise.py, Phase1.py, AutoROI.py; set KITS23_DATASET; `python TumorB_Segment.py train` (method 1) or `python TumorB_Segment.py train adaptive` (method 2). selected_slices_designB.csv lists the cases. Reproduced here on train: 0.782 and 0.651.
