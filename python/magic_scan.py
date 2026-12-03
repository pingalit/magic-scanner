#!/usr/bin/env python3
"""
magic_scan.py - offline "magic scan": find the page, flatten it, clean it, save a PDF.

Install:  pip install opencv-python numpy img2pdf
Optional (searchable PDF):  pip install ocrmypdf   (needs tesseract installed)

Usage:
  python magic_scan.py photo1.jpg photo2.jpg -o out.pdf            # colour "magic"
  python magic_scan.py *.jpg -o out.pdf --mode bw                  # crisp black & white
  python magic_scan.py *.jpg -o out.pdf --ocr                      # + searchable text
"""
import argparse, os, subprocess, sys, tempfile
import cv2
import numpy as np
import img2pdf


def order_corners(pts):
    pts = pts.reshape(4, 2).astype("float32")
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]], "float32")


def find_page(img):
    """Return the 4 page corners, or None if no clear page outline is found."""
    scale = 1000 / max(img.shape[:2])
    small = cv2.resize(img, None, fx=scale, fy=scale)
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.dilate(cv2.Canny(gray, 50, 150), np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    min_area = 0.2 * small.shape[0] * small.shape[1]
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:10]:
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) == 4 and cv2.contourArea(approx) > min_area:
            return order_corners(approx) / scale
    return None


def flatten(img, corners):
    tl, tr, br, bl = corners
    w = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    h = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], "float32")
    return cv2.warpPerspective(img, cv2.getPerspectiveTransform(corners, dst), (w, h))


def magic(img, mode):
    """Remove shadows/uneven light by dividing out the blurred background, then boost contrast."""
    k = max(31, (min(img.shape[:2]) // 20) | 1)  # odd kernel, scales with image
    if mode == "bw":
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        bg = cv2.medianBlur(cv2.dilate(gray, np.ones((7, 7), np.uint8)), k)
        norm = cv2.divide(gray, bg, scale=255)
        return cv2.adaptiveThreshold(norm, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 15)
    out = []
    for ch in cv2.split(img):
        bg = cv2.medianBlur(cv2.dilate(ch, np.ones((7, 7), np.uint8)), k)
        out.append(cv2.divide(ch, bg, scale=255))
    res = cv2.merge(out)
    lab = cv2.cvtColor(res, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2BGR)


def main():
    p = argparse.ArgumentParser(description="Offline document scanner")
    p.add_argument("images", nargs="+")
    p.add_argument("-o", "--output", default="scan.pdf")
    p.add_argument("--mode", choices=["color", "bw"], default="color")
    p.add_argument("--no-crop", action="store_true", help="skip page detection")
    p.add_argument("--ocr", action="store_true", help="make PDF searchable (needs ocrmypdf)")
    args = p.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        pages = []
        for i, path in enumerate(args.images):
            img = cv2.imread(path)
            if img is None:
                print(f"skip (unreadable): {path}"); continue
            corners = None if args.no_crop else find_page(img)
            if corners is None and not args.no_crop:
                print(f"no page edge found, using full image: {path}")
            page = magic(flatten(img, corners) if corners is not None else img, args.mode)
            out = os.path.join(tmp, f"p{i:04d}.jpg")
            cv2.imwrite(out, page, [cv2.IMWRITE_JPEG_QUALITY, 90])
            pages.append(out)
        if not pages:
            sys.exit("no pages processed")
        with open(args.output, "wb") as f:
            f.write(img2pdf.convert(pages))

    if args.ocr:
        subprocess.run(["ocrmypdf", "--optimize", "1", args.output, args.output], check=True)
    print(f"saved {len(pages)} page(s) -> {args.output}")


if __name__ == "__main__":
    main()
