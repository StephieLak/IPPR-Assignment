"""
TUMOR B - MAIN INTERFACE

Click an image in the list on the left. The page on the right (scroll down with the mouse
wheel or the scroll bar) shows every step so far for that image:

    1. Loading and normalization
    2. Phase 1: spatial filters        (anisotropic diffusion, median)
    3. Phase 1: histogram methods      (histogram equalization, CLAHE)
    4. Phase 1: frequency filters      (Butterworth low-pass, homomorphic)
    5. Metrics table                   (PSNR and CNR)
    6. Automatic ROI

HOW TO ADD A NEW STEP LATER (for example Phase 2):
    write one function like  section_roi(...)  below, and add it to the list in  build_sections().

Run:  python MainInterface.py
Needs: LoadDataAndNormalise.py, tumor_b_phase1.py, AutoROI.py and selected_slices.csv in the same folder.
(Tkinter comes with the normal Windows Python install.)
"""
import tkinter as tk
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from skimage.metrics import peak_signal_noise_ratio

from LoadDataAndNormalise import list_images, load_image
from Phase1 import ALGORITHMS, run_phase1, cnr
from AutoROI import find_roi

FIGURE_WIDTH = 14        # inches
DPI = 80                 # 14 inches x 80 = 1120 pixels wide

# A "panel" is one picture or text box. It is a dictionary:
#   kind     : "image" or "text"
#   title    : text above the picture
#   image    : the picture (for kind "image")
#   scale    : "fixed" shows gray levels 0-255, "auto" stretches the picture's own minimum..maximum
#   overlays : outlines drawn on the picture, a list of (mask, colour, is_ground_truth)
#   text     : the text (for kind "text")
#   span     : how many of the 3 columns the panel uses
# A "section" is a row of panels with a heading:
#   {"title": ..., "panels": [...], "histograms": True/False, "height": picture row height in inches}


# =====================================================================
#            STEP 1: COMPUTE EVERYTHING FOR ONE IMAGE (once)
# =====================================================================
_cache = {}      # the results of an image are kept, so clicking back to it is instant


def compute(image_info):
    image_id = image_info["image_id"]
    if image_id not in _cache:
        data = load_image(image_info["case"], image_info["slice"])    # loading + normalization
        results = run_phase1(data["normalized"])                       # the six Phase 1 algorithms
        roi = find_roi(data["normalized"])                             # automatic ROI
        _cache[image_id] = {"info": image_info, "data": data, "results": results, "roi": roi}
    return _cache[image_id]


# =====================================================================
#        STEP 2: ONE FUNCTION PER SECTION (each returns a section)
# =====================================================================
def image_panel(title, image, scale="fixed", overlays=()):
    return {"kind": "image", "title": title, "image": image, "scale": scale,
            "overlays": list(overlays), "span": 1}


def text_panel(title, text, span=1):
    return {"kind": "text", "title": title, "text": text, "span": span}


def section_normalization(c):
    data, info = c["data"], c["info"]
    ground_truth = [(data["tumor_gt"], "lime", True), (data["kidney_gt"], "cyan", True)]
    text = (f"case {info['case']}, slice {info['slice']}  ({info['set']})\n\n"
            f"normalization limits:\n  low  {data['low']:.0f}\n  high {data['high']:.0f}\n\n"
            f"ground-truth tumour : {int(data['tumor_gt'].sum())} px\n"
            f"ground-truth kidney : {int(data['kidney_gt'].sum())} px\n\n"
            "Green = tumour, cyan = kidney\n(ground truth, for checking only)")
    return {"title": "1. Loading and normalization", "height": 4.3, "histograms": False,
            "panels": [image_panel("Original (raw stored values)", data["original"], "auto"),
                       image_panel("Normalized 0-255 (input of Phase 1)", data["normalized"],
                                   "fixed", ground_truth),
                       text_panel("Information", text)]}


def phase1_group(c, title, method_names):
    """Normalized start image + two methods, with their histograms underneath."""
    panels = [image_panel("Normalized (start)", c["data"]["normalized"])]
    panels += [image_panel(name, c["results"][name]) for name in method_names]
    return {"title": title, "height": 4.3, "histograms": True, "panels": panels}


def section_spatial(c):
    return phase1_group(c, "2. Phase 1: spatial filters", ["Anisotropic diffusion", "Median filter"])


def section_histogram(c):
    return phase1_group(c, "3. Phase 1: histogram methods", ["Histogram equalization", "CLAHE"])


def section_frequency(c):
    return phase1_group(c, "4. Phase 1: frequency filters", ["Butterworth low-pass", "Homomorphic filter"])


def section_metrics(c):
    data = c["data"]
    tumor, kidney, start = data["tumor_gt"], data["kidney_gt"], data["normalized"]
    lines = [f"{'method':<26}{'PSNR (dB)':>10}{'CNR':>8}",
             f"{'Normalized (start)':<26}{'-':>10}{cnr(start, tumor, kidney):>8.2f}"]
    for name, image in c["results"].items():
        is_noise_filter = ALGORITHMS[name][1]
        psnr = f"{peak_signal_noise_ratio(start, image, data_range=255):.1f}" if is_noise_filter else "-"
        lines.append(f"{name:<26}{psnr:>10}{cnr(image, tumor, kidney):>8.2f}")
    lines += ["", "PSNR: closeness to the normalized image (only for the noise filters).",
              "CNR : how much the tumour stands out from the kidney (higher = more).",
              "Both are measured with the ground truth (evaluation only)."]
    return {"title": "5. Metrics", "height": 3.0, "histograms": False,
            "panels": [text_panel("PSNR and CNR", "\n".join(lines), span=3)]}


def section_roi(c):
    data, found = c["data"], c["roi"]
    roi, body = found["roi"], found["body"]
    tumor, kidney = data["tumor_gt"], data["kidney_gt"]
    outlines = [(roi, "red", False), (data["tumor_gt"], "lime", True)]
    inside_only = np.where(roi, data["normalized"], 0)
    tumor_in = 100 * (tumor & roi).sum() / max(tumor.sum(), 1)
    text = (f"ROI size: {100 * roi.sum() / max(body.sum(), 1):.1f}% of the body\n"
            f"tumour inside the ROI: {tumor_in:.1f}%\n"
            f"spine found: {'no (fallback used)' if found['fallback'] else 'yes'}\n\n"
            "Red = automatic ROI\nGreen = ground-truth tumour\n(for checking only)")
    return {"title": "6. Automatic ROI", "height": 4.3, "histograms": False,
            "panels": [image_panel("Normalized + ROI outline", data["normalized"], "fixed", outlines),
                       image_panel("Inside the ROI only", inside_only),
                       text_panel("ROI numbers", text)]}


def build_sections(c):
    """THE LIST OF STEPS. To add a step, write a section_... function and add it here."""
    return [section_normalization(c), section_spatial(c), section_histogram(c),
            section_frequency(c), section_metrics(c), section_roi(c)]


# =====================================================================
#          STEP 3: DRAW THE SECTIONS ONTO ONE TALL PICTURE
# =====================================================================
def build_figure(image_info, show_ground_truth=True):
    sections = build_sections(compute(image_info))

    # work out the row heights (in inches): heading, pictures, and histograms if wanted
    row_heights = []
    for section in sections:
        row_heights += [0.45, section["height"]] + ([1.9] if section["histograms"] else [])
    figure = Figure(figsize=(FIGURE_WIDTH, sum(row_heights)), dpi=DPI)
    grid = figure.add_gridspec(len(row_heights), 3, height_ratios=row_heights, hspace=0.35,
                               wspace=0.08, left=0.03, right=0.97, top=0.995, bottom=0.005)

    row = 0
    for section in sections:
        heading = figure.add_subplot(grid[row, :])                 # the section heading
        heading.axis("off")
        heading.text(0, 0.3, section["title"], fontsize=15, fontweight="bold")

        column = 0
        for panel in section["panels"]:
            ax = figure.add_subplot(grid[row + 1, column:column + panel["span"]])
            if panel["kind"] == "image":
                if panel["scale"] == "fixed":
                    ax.imshow(panel["image"], cmap="gray", vmin=0, vmax=255)
                else:
                    ax.imshow(panel["image"], cmap="gray")
                for mask, colour, is_ground_truth in panel["overlays"]:
                    if show_ground_truth or not is_ground_truth:
                        ax.contour(mask, levels=[0.5], colors=colour, linewidths=1.0)
                ax.axis("off")
                ax.set_title(panel["title"], fontsize=11)
            else:
                ax.axis("off")
                ax.set_title(panel["title"], fontsize=11)
                ax.text(0, 1, panel["text"], va="top", family="monospace", fontsize=10)
            if section["histograms"] and panel["kind"] == "image":
                hist_ax = figure.add_subplot(grid[row + 2, column])
                hist_ax.hist(panel["image"].ravel(), bins=64, range=(0, 255), color="gray")
                hist_ax.set_yscale("log")
                hist_ax.set_xlabel("gray level")
                hist_ax.set_title("histogram (log scale)", fontsize=9)
            column += panel["span"]
        row += 2 + (1 if section["histograms"] else 0)
    return figure


# =====================================================================
#                    STEP 4: THE WINDOW (Tkinter)
# =====================================================================
def main():
    images = list_images()                                  # the 50 chosen images

    window = tk.Tk()
    window.title("Tumor B - results for every image")
    window.geometry("1400x850")

    # ----- left side: the list of images -----
    left = tk.Frame(window)
    left.pack(side="left", fill="y", padx=5, pady=5)
    tk.Label(left, text="Click an image:", font=("Arial", 11, "bold")).pack(anchor="w")
    list_frame = tk.Frame(left)
    list_frame.pack(fill="y", expand=True)
    image_list = tk.Listbox(list_frame, width=26, font=("Consolas", 10), exportselection=False)
    list_scroll = tk.Scrollbar(list_frame, command=image_list.yview)
    image_list.config(yscrollcommand=list_scroll.set)
    image_list.pack(side="left", fill="y", expand=True)
    list_scroll.pack(side="left", fill="y")
    for info in images:
        image_list.insert("end", f"{info['image_id']}  {info['set']}")

    show_gt = tk.BooleanVar(value=True)                     # the check box
    tk.Checkbutton(left, text="Show ground-truth\noutlines (check only)", variable=show_gt,
                   justify="left").pack(anchor="w", pady=8)
    status = tk.Label(left, text="Select an image", fg="gray30", wraplength=190, justify="left")
    status.pack(anchor="w")

    # ----- right side: a scrollable page -----
    right = tk.Frame(window)
    right.pack(side="left", fill="both", expand=True)
    page = tk.Canvas(right, bg="white")
    page_scroll = tk.Scrollbar(right, command=page.yview)
    page.config(yscrollcommand=page_scroll.set)
    page_scroll.pack(side="right", fill="y")
    page.pack(side="left", fill="both", expand=True)
    window.bind_all("<MouseWheel>", lambda event: page.yview_scroll(int(-event.delta / 120), "units"))

    def show_selected(event=None):
        chosen = image_list.curselection()
        if not chosen:
            return
        info = images[chosen[0]]
        status.config(text=f"Working on {info['image_id']} ...")
        window.update_idletasks()
        try:
            figure = build_figure(info, show_gt.get())
        except Exception as error:                          # show the problem instead of crashing
            status.config(text=f"Error: {error}")
            raise
        page.delete("all")                                  # remove the previous picture
        figure_canvas = FigureCanvasTkAgg(figure, master=page)
        widget = figure_canvas.get_tk_widget()
        width, height = int(FIGURE_WIDTH * DPI), int(figure.get_figheight() * DPI)
        widget.config(width=width, height=height)
        page.create_window(0, 0, window=widget, anchor="nw")
        page.config(scrollregion=(0, 0, width, height))
        page.yview_moveto(0)                                # back to the top
        figure_canvas.draw()
        page.figure_canvas = figure_canvas                  # keep a reference so it is not deleted
        status.config(text=f"{info['image_id']} ({info['set']})")

    image_list.bind("<<ListboxSelect>>", show_selected)     # clicking (or the arrow keys) shows the image
    show_gt.trace_add("write", lambda *args: show_selected())

    image_list.selection_set(0)                             # start with the first image
    show_selected()
    window.mainloop()


if __name__ == "__main__":
    main()