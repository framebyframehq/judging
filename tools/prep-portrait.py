"""prep-portrait.py - turn a raw studio portrait into a clean transparent asset.

Pipeline: BiRefNet (portrait) mask -> guided-filter edge snap -> hole fill / island cleanup
-> colour de-contamination of the edge -> optional crop + bottom fade -> WebP + PNG
-> diagnostic sheet (levels-boosted composites on several backgrounds).

Run with the ComfyUI venv (torch + CUDA, timm, opencv, kornia):
  C:\\Users\\mpzab\\ComfyUI-Installs\\ComfyUI\\ComfyUI\\.venv\\Scripts\\python.exe tools\\prep-portrait.py IN.jpg --out-dir out --name hero
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

MODEL_ID = "ZhengPeng7/BiRefNet-portrait"
DIAG_BACKGROUNDS = [("#090B10 (hero)", "#090B10"), ("light gray", "#C8CCD2"), ("deep blue", "#0F2A6B")]


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def load_model(device: str):
    from transformers import AutoModelForImageSegmentation

    model = AutoModelForImageSegmentation.from_pretrained(MODEL_ID, trust_remote_code=True)
    model.to(device).eval()
    if device == "cuda":
        model.half()
    return model


@torch.no_grad()
def predict_alpha(model, rgb: np.ndarray, device: str, size: int = 1024) -> np.ndarray:
    h, w = rgb.shape[:2]
    x = torch.from_numpy(rgb).permute(2, 0, 1).float().div(255.0)[None].to(device)
    x = F.interpolate(x, size=(size, size), mode="bilinear", align_corners=False)
    mean = torch.tensor([0.485, 0.456, 0.406], device=device).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], device=device).view(1, 3, 1, 1)
    x = (x - mean) / std
    if device == "cuda":
        x = x.half()
    out = model(x)
    pred = out[-1] if isinstance(out, (list, tuple)) else out
    pred = pred.float().sigmoid()
    pred = F.interpolate(pred, size=(h, w), mode="bilinear", align_corners=False)
    return pred[0, 0].cpu().numpy()


def refine_alpha(rgb: np.ndarray, alpha: np.ndarray, device: str) -> np.ndarray:
    import kornia

    # Keep the main subject, fill holes (dark shirt on dark bg often leaves holes in the mask).
    binary = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if n > 1:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        binary = (lab == keep).astype(np.uint8)
    inv = 1 - binary
    n2, lab2, stats2, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    border = set(np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])))
    for i in range(1, n2):
        if i not in border and stats2[i, cv2.CC_STAT_AREA] < 0.02 * binary.size:
            binary[lab2 == i] = 1

    # Inside the hole-filled body force alpha to 1; keep the model's soft values at the rim (hair).
    core = cv2.erode(binary, np.ones((9, 9), np.uint8))
    a = np.where(core > 0, 1.0, alpha * binary.astype(np.float32) + alpha * 0)
    a = np.where((binary > 0) & (core == 0), np.maximum(alpha, 0.0), a)
    a = np.where(binary == 0, alpha * (cv2.dilate(binary, np.ones((15, 15), np.uint8)) > 0), a).astype(np.float32)

    # Edge snap with a guided filter driven by the photo itself.
    guide = torch.from_numpy(rgb).permute(2, 0, 1).float().div(255.0)[None].to(device)
    src = torch.from_numpy(a)[None, None].to(device)
    guide_g = guide.mean(1, keepdim=True)
    snapped = kornia.filters.guided_blur(guide_g, src, kernel_size=9, eps=1e-3)
    a = snapped[0, 0].clamp(0, 1).cpu().numpy()
    # Mild contrast curve so the semi-transparent halo shrinks without eating hair.
    a = np.clip((a - 0.04) / 0.92, 0, 1)
    a = a * a * (3 - 2 * a) * 0.35 + a * 0.65
    return a.astype(np.float32)


def decontaminate(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Remove the studio-grey backdrop colour from semi-transparent edge pixels."""
    bgmask = alpha < 0.02
    bg = np.median(rgb[bgmask].reshape(-1, 3), axis=0) if bgmask.sum() > 100 else np.array([20.0, 20.0, 20.0])
    img = rgb.astype(np.float32)
    a = alpha[..., None]
    fg = (img - (1 - a) * bg) / np.maximum(a, 0.08)
    fg = np.clip(fg, 0, 255)
    edge = ((alpha > 0.02) & (alpha < 0.98))[..., None]
    return np.where(edge, fg, img).astype(np.uint8)


def parse_crop(spec: str | None, w: int, h: int) -> tuple[int, int, int, int]:
    if not spec:
        return 0, 0, w, h
    if ":" in spec and "," not in spec:  # aspect, e.g. 4:5, centred on the subject later
        aw, ah = (float(v) for v in spec.split(":"))
        cw = min(w, int(h * aw / ah))
        ch = int(cw * ah / aw)
        return (w - cw) // 2, 0, (w - cw) // 2 + cw, min(h, ch)
    x0, y0, x1, y1 = (int(float(v)) for v in spec.split(","))
    return max(0, x0), max(0, y0), min(w, x1), min(h, y1)


def bottom_fade(alpha: np.ndarray, px: int) -> np.ndarray:
    if px <= 0:
        return alpha
    h = alpha.shape[0]
    ramp = np.ones(h, np.float32)
    ramp[h - px :] = np.linspace(1, 0, px, dtype=np.float32) ** 1.5
    return alpha * ramp[:, None]


def composite(rgba: Image.Image, bg_hex: str, gamma: float) -> Image.Image:
    bg = Image.new("RGBA", rgba.size, hex_to_rgb(bg_hex) + (255,))
    out = Image.alpha_composite(bg, rgba).convert("RGB")
    if gamma != 1.0:
        arr = np.asarray(out).astype(np.float32) / 255.0
        out = Image.fromarray((np.power(arr, gamma) * 255).clip(0, 255).astype(np.uint8))
    return out


def diagnostic_sheet(rgba: Image.Image, path: Path, boost_gamma: float = 0.45) -> None:
    h_target = 760
    scale = h_target / rgba.height
    small = rgba.resize((int(rgba.width * scale), h_target), Image.LANCZOS)
    tiles = []
    for _, bg in DIAG_BACKGROUNDS:
        tiles.append(composite(small, bg, 1.0))
        tiles.append(composite(small, bg, boost_gamma))
    cols = len(DIAG_BACKGROUNDS)
    tw, th = small.size
    sheet = Image.new("RGB", (tw * cols, th * 2), (40, 40, 40))
    for i in range(cols):
        sheet.paste(tiles[i * 2], (i * tw, 0))
        sheet.paste(tiles[i * 2 + 1], (i * tw, th))
    sheet.save(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    ap.add_argument("--name", default=None, help="output basename (default: input stem)")
    ap.add_argument("--crop", default=None, help="'x0,y0,x1,y1' in source pixels, or an aspect like '4:5' (top-aligned, centred)")
    ap.add_argument("--max-side", type=int, default=2000, help="downscale the result so its longest side is at most this")
    ap.add_argument("--fade-bottom", type=int, default=0, help="soft alpha fade over the last N px of the crop")
    ap.add_argument("--webp-quality", type=int, default=92)
    ap.add_argument("--no-diag", action="store_true")
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    name = args.name or args.input.stem
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rgb = np.asarray(Image.open(args.input).convert("RGB"))
    h, w = rgb.shape[:2]
    print(f"[prep] {args.input.name} {w}x{h} on {device}")

    model = load_model(device)
    alpha = predict_alpha(model, rgb, device)
    alpha = refine_alpha(rgb, alpha, device)
    fg = decontaminate(rgb, alpha)

    x0, y0, x1, y1 = parse_crop(args.crop, w, h)
    fg, alpha = fg[y0:y1, x0:x1], alpha[y0:y1, x0:x1]
    alpha = bottom_fade(alpha, args.fade_bottom)

    rgba = np.dstack([fg, (alpha * 255).round().astype(np.uint8)])
    img = Image.fromarray(rgba, "RGBA")
    if max(img.size) > args.max_side:
        s = args.max_side / max(img.size)
        img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)

    webp, png = args.out_dir / f"{name}.webp", args.out_dir / f"{name}.png"
    img.save(webp, "WEBP", quality=args.webp_quality, method=6, exact=True)
    img.save(png, "PNG", optimize=True)
    print(f"[prep] wrote {webp} ({webp.stat().st_size // 1024} KB), {png} ({png.stat().st_size // 1024} KB) size={img.size}")

    if not args.no_diag:
        diag = args.out_dir / f"{name}_diagnostic.png"
        diagnostic_sheet(img, diag)
        print(f"[prep] diagnostic sheet: {diag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
