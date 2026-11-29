"""Voice audition (task T08): every hero's voice from cast.yaml in one wav to listen to.

Part 1: one short line per hero. Part 2: the three men (same clone, different fx) say the
same sentence, so they can be told apart by ear. Output: work/audition/audition.wav.
Usage: .venv/bin/python tools/audition.py
"""

import subprocess
from pathlib import Path

from hivewood.voices import Holos, load_voices, voice_episode

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "audition"
GAP = 0.7  # seconds of silence between lines

OWN = [
    ("opanas", "Куме, я вам зараз таке розкажу, що ви й не повірите."),
    ("stepan", "Та годі вам, куме, я це ще вчора на базарі чув."),
    ("odarka", "Опанасе! Ти знову біля тину стоїш? А корова сама себе подоїть?"),
    ("hryts", "Ех, діти. За моїх часів плітки були довші, а тини нижчі."),
    ("chort", "Хе-хе, а я ж нічого й не казав. Воно саме якось розійшлося."),
    ("hnidko", "Мене хоч би хто спитав. Я ж усе бачу з-за воза."),
]
SAME = "Доброго ранку, куме! Чули, що в селі коїться?"
MEN = ["opanas", "stepan", "hryts"]


def main() -> None:
    lines = [{"who": w, "ua": t} for w, t in OWN] + [{"who": w, "ua": SAME} for w in MEN]
    clips = voice_episode({"lines": lines}, load_voices(ROOT), OUT / "clips", ROOT, Holos())
    inputs, graph = [], []
    for n, clip in enumerate(clips):
        inputs += ["-i", str(OUT / "clips" / clip.file)]
        graph.append(f"[{n}]apad=pad_dur={GAP}[a{n}];")
    joined = "".join(f"[a{n}]" for n in range(len(clips)))
    dst = OUT / "audition.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
         "".join(graph) + f"{joined}concat=n={len(clips)}:v=0:a=1", str(dst)],
        check=True,
    )  # fmt: skip
    for n, clip in enumerate(clips, 1):
        print(f"{n}. {clip.who}{' (stand-in)' if clip.stand_in else ''}: {lines[n - 1]['ua']}")
    print(dst)


if __name__ == "__main__":
    main()
