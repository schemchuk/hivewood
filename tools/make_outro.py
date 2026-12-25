"""Make `assets/outro.mp4`: Бзинька asks for a like and a subscription.

Run from the repo root: `python tools/make_outro.py`. Needs google-chrome, ffmpeg and the
HolosTTS voice of the show.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from hivewood import outro
from hivewood.voices import Engines, load_voices, synthesize

ROOT = Path(__file__).resolve().parents[1]
TEXT = "Тисни лайк і підписуйся! Бо вжалю!"

STYLE = (
    "html,body{margin:0;width:1080px;height:1920px;overflow:hidden;font-family:sans-serif}"
    "#shadow{display:none}"
)
BACK = """<body style="background:#ffd34d;text-align:center;color:#3a2a1e">
<div style="position:absolute;top:170px;width:100%;font:900 120px sans-serif">Лайк&nbsp;❤</div>
<div style="position:absolute;top:330px;width:100%;font:900 96px sans-serif">і підписка!</div>
<div style="position:absolute;top:1390px;left:190px;width:700px;padding:52px 0;border-radius:90px;
background:#e5322d;color:#fff;font:900 76px sans-serif;border:10px solid #3a2a1e">ПІДПИСАТИСЯ</div>
</body>"""


def shot(html: str, png: Path, work: Path) -> None:
    page = work / f"{png.stem}.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><style>{STYLE}</style>{html}", "utf-8")
    subprocess.run(
        ["google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars",
         f"--user-data-dir={work / 'chrome'}", "--default-background-color=00000000",
         "--window-size=1080,1920", f"--screenshot={png}", page.as_uri()],
        check=True, capture_output=True,
    )  # fmt: skip


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        back, bee, voice = work / "back.png", work / "bee.png", work / "voice.wav"
        shot(BACK, back, work)
        svg = (ROOT / "art/drawn/heroes/bzynka.svg").read_text("utf-8")
        svg = svg.replace("<svg ", '<svg width="1500" height="2000" ', 1)
        # the bee is small in her 300x400 sheet: drawn large and centred
        shot(f'<div style="position:absolute;left:-210px;top:-60px">{svg}</div>', bee, work)
        synthesize(TEXT, load_voices(ROOT)["bzynka"], voice, ROOT, Engines())
        (ROOT / outro.CLIP).parent.mkdir(exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(back), "-loop", "1",
             "-i", str(bee), "-i", str(voice), "-filter_complex",
             "[0:v][1:v]overlay=x='18*sin(2*PI*t*1.3)':y='30*sin(2*PI*t*2)',format=yuv420p[v];"
             "[2:a]adelay=200:all=1,apad[a]",
             "-map", "[v]", "-map", "[a]", "-t", str(outro.SECONDS), "-r", "30", "-c:v",
             "libx264", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2",
             str(ROOT / outro.CLIP)],
            check=True,
        )  # fmt: skip
        length = subprocess.run(
            ["ffprobe", "-v", "error", "-of", "csv=p=0", "-show_entries", "format=duration",
             str(voice)], check=True, capture_output=True, text=True,
        ).stdout.strip()  # fmt: skip
        print(f"voice {length} s, clip {outro.SECONDS} s")


if __name__ == "__main__":
    main()
