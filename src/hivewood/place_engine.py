"""The engine that draws a new place (T85, his pick 2026-12-23: our own computer, free).

SDXL base 1.0 with IP-Adapter (ViT-H), his pictures as the style, on the CPU torch of the
voices: no GPU and 14 GB of RAM, so bfloat16 and 10-20 minutes a picture. It runs in a child
process (`run`), niced, so the bot gives all of its memory back when it ends, and the build
calls it before voices and render, never beside them. Weights come from the Hugging Face cache
(~10 GB, fetched on the first drawing). Licences: SDXL base 1.0 CreativeML Open RAIL++-M
(commercial use allowed), IP-Adapter Apache-2.0.

    python -m hivewood.place_engine --prompt "..." --style a.jpeg b.jpeg --out p.png
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

BASE = "stabilityai/stable-diffusion-xl-base-1.0"
ADAPTER = "h94/IP-Adapter"
ADAPTER_WEIGHTS = "ip-adapter_sdxl_vit-h.safetensors"
WIDTH, HEIGHT = 1344, 768  # an SDXL size near his pictures' 1376 x 768
STEPS = 24
GUIDANCE = 6.0
STYLE_SCALE = 0.6  # how much of his pictures' look; the words keep the rest
STYLES = 4  # his pictures given as the style, at most
TIMEOUT = 3600  # seconds for one picture, loading included
NEGATIVE = (
    "people, person, man, woman, child, animal, text, letters, writing, watermark, signature, "
    "photo, photorealistic, 3d render, blurry, frame, border"
)


class EngineError(Exception):
    pass


def run(prompt: str, style: list[Path], out: Path, timeout: int = TIMEOUT) -> Path:
    """Draw one picture in a child process; the picture, or EngineError."""
    # niced, and no preexec_fn: the bot has threads
    cmd = ["nice", "-n", "10", sys.executable, "-m", "hivewood.place_engine"]
    cmd += ["--prompt", prompt, "--out", str(out)]
    cmd += ["--style", *(str(p) for p in style[:STYLES])]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise EngineError(f"no picture in {timeout} s") from None
    if done.returncode != 0 or not out.is_file():
        tail = (done.stderr or done.stdout).strip()[-300:]
        raise EngineError(f"exit {done.returncode}: {tail}")
    return out


def draw(prompt: str, style: list[Path], out: Path, steps: int = STEPS, seed: int = 0) -> Path:
    """In the child: load SDXL with the adapter and draw."""
    import torch
    from diffusers import StableDiffusionXLPipeline
    from PIL import Image
    from transformers import CLIPVisionModelWithProjection

    torch.set_num_threads(os.cpu_count() or 4)
    dtype = torch.bfloat16
    encoder = CLIPVisionModelWithProjection.from_pretrained(
        ADAPTER, subfolder="models/image_encoder", torch_dtype=dtype
    )
    pipe = StableDiffusionXLPipeline.from_pretrained(
        BASE, image_encoder=encoder, torch_dtype=dtype, variant="fp16", use_safetensors=True
    )
    pipe.load_ip_adapter(ADAPTER, subfolder="sdxl_models", weight_name=ADAPTER_WEIGHTS)
    pipe.set_ip_adapter_scale(STYLE_SCALE)
    looks = [Image.open(p).convert("RGB") for p in style[:STYLES]]
    with torch.inference_mode():
        image = pipe(
            prompt=prompt,
            negative_prompt=NEGATIVE,
            ip_adapter_image=[looks],  # one adapter, his pictures together as the style
            width=WIDTH,
            height=HEIGHT,
            num_inference_steps=steps,
            guidance_scale=GUIDANCE,
            generator=torch.Generator().manual_seed(seed),
        ).images[0]
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--style", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--steps", type=int, default=STEPS)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    draw(args.prompt, args.style, args.out, args.steps, args.seed)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
