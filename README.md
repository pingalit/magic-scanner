# Kosha Docs

A document scanner that runs entirely in the browser. Take photos of pages, and it finds the page edges, flattens the perspective, cleans out shadows, and saves the result as one multi-page PDF or a ZIP of JPEGs.

Nothing is uploaded. The page is one self-contained `index.html` with no libraries, fonts or other network requests. All image processing happens on the device.

## Features

- Take a photo with the camera or add existing photos (several at once)
- Automatic page detection, with a corner editor (pencil icon on each page) to fix it by hand
- Looks: Magic colour (shadow and tint removal), Grey, Black & white, Original, with an intensity slider for the first three
- Rotate, reorder and delete pages (deletes can be undone)
- Name the document; save as `<name>.pdf` or `<name>.zip` (`<name> - page 01.jpg`, ...)
- New document clears the session (also undoable)

Scans live in memory only. Closing or reloading the page discards anything not saved.

## Use it

Open `public/index.html` in any modern browser, or deploy it.

### Cloudflare Workers (kosha-docs.pedra.space)

`wrangler.jsonc` deploys `public/` as a static-assets Worker (no server code) on the custom domains `kosha-docs.pedra.space` and `kosha.pedra.space`. `public/_headers` sets a Content-Security-Policy that blocks every network request, so the browser itself enforces that nothing is uploaded.

Requires the `pedra.space` zone to be on Cloudflare.

Deploy from your machine:

```
npx wrangler login
npx wrangler deploy
```

Or deploy on every push: Cloudflare dashboard > Workers & Pages > Create > Import a repository, pick this repo, keep the default deploy command (`npx wrangler deploy`).

### GitHub Pages

Settings > Pages > Deploy from a branch > `main`, folder `/public`... GitHub Pages only offers `/` or `/docs`, so for Pages rename `public/` to `docs/`. Note that `_headers` is ignored there.

The camera button uses the phone's file picker with `capture="environment"`, so it needs no camera permission.

## How it works

| Step | Method |
|---|---|
| Page detection | Downscale to 300 px, Otsu threshold, largest bright connected region away from the photo border, extreme points for the four corners |
| Flattening | 4-point homography solved by Gaussian elimination, inverse mapping with bilinear sampling (output capped at 2200 px) |
| Magic colour | Per-channel background estimate (block max, box blur, bilinear upsample), divide it out, then contrast stretch and a mild saturation boost |
| Black & white | Same background normalisation on luminance, then a soft threshold |
| PDF | Hand-written PDF 1.4: one DCTDecode (JPEG) image per page, A4 width, height follows the scan |
| ZIP | Hand-written ZIP, stored (no compression, JPEGs are already compressed), CRC-32 |

Detection works best on a dark, plain surface with even light. A strong shadow or a white table can confuse it; use Adjust corners.

## Python companion

`python/magic_scan.py` does the same pipeline with OpenCV, plus optional OCR to make the PDF searchable:

```
pip install opencv-python numpy img2pdf
python python/magic_scan.py photos/*.jpg -o scan.pdf --mode bw
python python/magic_scan.py photos/*.jpg -o scan.pdf --ocr   # needs ocrmypdf + tesseract
```

## Ideas

- OCR in the browser (searchable PDF)
- Better edge detection (Canny + contour quadrilateral fit)
- Save the session to IndexedDB so a reload doesn't lose pages
- Installable PWA with offline support

## License

[MIT](LICENSE) © 2026 Theja Ram Pingali
