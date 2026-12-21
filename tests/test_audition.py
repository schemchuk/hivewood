"""T77: new voices by his audition, with a fake engine and a fake Telegram."""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from hivewood import audio, audition, voices
from hivewood.audition import Role, Take
from hivewood.telegram import check_question, check_statement
from test_voices import FakeEngine, write_wav

REPO = Path(__file__).resolve().parents[1]

# Free presets: sixteen men's voices, ten women's.
PITCH = {f"M{n:02d}": 90.0 + 4 * n for n in range(1, 17)} | {
    f"F{n:02d}": 190.0 + 6 * n for n in range(1, 11)
}  # fmt: skip


class Engines(voices.Engines):
    def __init__(self):
        self.fake = FakeEngine()
        super().__init__(holos=self.fake, tts_uk=self.fake)


class FakeTelegram:
    def __init__(self):
        self.audios, self.messages, self.removed = [], [], []

    def send_audio(self, chat_id, path, caption):
        check_statement(caption)
        self.audios.append((path.name, caption))
        return 60 + len(self.audios)

    def send_message(self, chat_id, text, *, buttons=None):
        check_question(text, buttons) if buttons is not None else check_statement(text)
        self.messages.append((text, buttons))
        return 70 + len(self.messages)

    def remove_buttons(self, chat_id, message_id):
        self.removed.append(message_id)


class Bot:
    def __init__(self, root):
        self.root, self.owner_id, self.telegram = root, 1, FakeTelegram()


@pytest.fixture
def root(tmp_path, monkeypatch):
    shutil.copytree(REPO / "characters", tmp_path / "characters")
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav")
    monkeypatch.setattr(audio, "finish", lambda src, dst, fx: shutil.copy(src, dst))
    monkeypatch.setattr(audition, "_mp3", lambda wav, mp3: shutil.copy(wav, mp3))
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for k, v in (("user.email", "t@t"), ("user.name", "t")):
        subprocess.run(["git", "config", k, v], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=tmp_path, check=True)
    return tmp_path


def cast(root):
    return yaml.safe_load((root / "characters/cast.yaml").read_text("utf-8"))


# --- the engines and the cast check ------------------------------------------------------


def test_a_base_names_its_engine():
    path = Path("cast.yaml")
    base = voices._base(path, "b", {"engine": "tts_uk", "speaker": "mykyta"})
    assert base.engine == "tts_uk" and base.speaker == "mykyta"
    assert voices._base(path, "h", {"presets": ["S1"]}).engine == "holos"
    with pytest.raises(voices.CastError, match="unknown engine"):
        voices._base(path, "x", {"engine": "espeak"})
    with pytest.raises(voices.CastError, match="tts_uk needs a speaker"):
        voices._base(path, "x", {"engine": "tts_uk", "speaker": "olena"})


def test_engines_route_each_base_to_its_engine(tmp_path):
    holos, tts = FakeEngine(), FakeEngine()
    engines = voices.Engines(holos=holos, tts_uk=tts)
    engines.say("а", voices.Base("h", presets=("S1",)), tmp_path, tmp_path / "1.wav")
    engines.say(
        "б", voices.Base("t", engine="tts_uk", speaker="lada"), tmp_path, tmp_path / "2.wav"
    )
    assert holos.said == [("а", "h")] and tts.said == [("б", "t")]


def test_holos_keys_stay_and_tts_uk_keys_differ(tmp_path):
    holos = voices.Voice("x", voices.Base("h", presets=("S1",)))
    lada = voices.Voice("x", voices.Base("t", engine="tts_uk", speaker="lada"))
    tetiana = voices.Voice("x", voices.Base("t", engine="tts_uk", speaker="tetiana"))
    keys = {voices.clip_key("а", v, tmp_path) for v in (holos, lada, tetiana)}
    assert len(keys) == 3


def test_the_real_cast_has_unique_voices(root):
    found = voices.load_voices(root)
    ids = [v.base.identity() for k, v in found.items() if not v.stand_in]
    assert len(ids) == len(set(ids))


def test_two_roles_on_one_base_are_refused(root):
    data = cast(root)
    data["heroes"]["hryts"]["voice"]["base"] = "mix_wolf"  # Степан's
    (root / "characters/cast.yaml").write_text(yaml.safe_dump(data, allow_unicode=True))
    with pytest.raises(voices.CastError, match="hryts and stepan share one voice"):
        voices.load_voices(root)


def test_a_role_with_the_same_presets_is_refused(root):
    data = cast(root)
    data["roles"] = {"narrator": {"voice": {"base": {"presets": ["Speaker_11", "Speaker_34"]}}}}
    (root / "characters/cast.yaml").write_text(yaml.safe_dump(data, allow_unicode=True))
    with pytest.raises(voices.CastError, match="stepan and narrator share one voice"):
        voices.load_voices(root)


def test_his_clone_outside_opanas_is_refused(root):
    data = cast(root)
    data["heroes"]["chort"]["voice"]["base"] = "volodymyr"
    data["heroes"]["opanas"]["voice"]["base"] = "mix_chort"
    (root / "characters/cast.yaml").write_text(yaml.safe_dump(data, allow_unicode=True))
    with pytest.raises(voices.CastError, match="his clone"):
        voices.load_voices(root)


# --- choosing the takes ------------------------------------------------------------------


def test_plan_gives_disjoint_takes_by_register():
    roles = [
        Role("bear", "Б", "рядок", register="low"),
        Role("bee", "Бз", "рядок", register="female", speaker="lada"),
        Role("pylyp", "П", "рядок", register="male", speaker="mykyta"),
    ]
    got = audition.plan(roles, PITCH, used={"M06"})
    bear, bee, pylyp = got["bear"], got["bee"], got["pylyp"]
    assert bear[0].presets() == ("M01", "M02")  # the lowest first
    assert bee[0].base == {"engine": "tts_uk", "speaker": "lada"}
    assert all(p.startswith("F") for t in bee[1:] for p in t.presets())
    assert pylyp[0].base["speaker"] == "mykyta"
    every = [p for ts in got.values() for t in ts for p in (*t.presets(), t.base.get("speaker"))]
    every = [p for p in every if p]
    assert len(every) == len(set(every)) and "M06" not in every


def test_plan_stops_when_no_voice_is_left():
    got = audition.plan([Role("a", "А", "р", register="female")], {"F01": 200.0}, used=set())
    assert got == {"a": []}


def test_plan_skips_a_speaker_in_use():
    role = Role("p", "П", "р", register="male", speaker="mykyta")
    got = audition.plan([role], PITCH, used={"mykyta"})
    assert all("speaker" not in t.base for t in got["p"])


# --- making, sending, picking ------------------------------------------------------------


def test_make_send_and_pick(root):
    engines = Engines()
    made = audition.make(root, ["narrator", "bzynka"], engines, PITCH)
    assert [len(a.takes) for a in made] == [3, 3]
    narrator = made[0]
    assert (root / "work/audition/narrator/take-1.wav").is_file()
    assert engines.fake.said[0][0].startswith("Плітківці")

    bot = Bot(root)
    message = audition.send(bot, narrator)
    assert len(bot.telegram.audios) == 3
    text, buttons = bot.telegram.messages[-1]
    assert text.endswith("?") and buttons[0][1] == ("Варіант 2", "vpick:narrator.2")

    said = audition.button(bot, "vpick", "narrator.2", message)
    assert said == "Голос обрано."
    role = cast(root)["roles"]["narrator"]
    assert role["voice"]["base"] == narrator.takes[1].base
    assert "narrator" in voices.load_voices(root)
    log = subprocess.run(
        ["git", "log", "--oneline", "-1"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "content: voice for narrator" in log
    assert audition.button(bot, "vpick", "narrator.1", message) == "Ця кнопка вже не активна."
    # the cast file keeps its comments above the roles block
    assert (root / "characters/cast.yaml").read_text("utf-8").startswith("# Heroes of Плітківці")


def test_a_picked_role_is_not_auditioned_again(root):
    engines = Engines()
    a = audition.make(root, ["siryi"], engines, PITCH)[0]
    audition.pick(root, a, a.takes[0], "Сірий", commit=False)
    with pytest.raises(audition.AuditionError, match="already has a voice"):
        audition.make(root, ["siryi"], engines, PITCH)


def test_more_takes_never_repeat_what_was_offered(root, monkeypatch):
    engines = Engines()
    first = audition.make(root, ["medunko"], engines, PITCH)[0]
    before = set(first.offered)
    monkeypatch.setattr(
        audition, "make_apart", lambda r, ids: audition.make(r, ids, engines, PITCH)
    )
    bot = Bot(root)
    message = audition.send(bot, first)
    assert audition.button(bot, "vmore", "medunko", message) == "Роблю інші."
    again = audition.load(root, "medunko")
    now = {p for t in again.takes for p in t.presets()}
    assert now and not now & before
    assert again.message_id != message


def test_unknown_role_and_other_buttons(root):
    with pytest.raises(audition.AuditionError, match="unknown roles"):
        audition.make(root, ["nobody"], Engines(), PITCH)
    assert audition.button(Bot(root), "approve", "001", 5) is None


def test_roles_file_is_valid():
    roles = audition.load_roles(REPO)
    assert set(roles) == {"narrator", "pylyp", "bzynka", "medunko", "siryi", "koliuchka"}
    speakers = [r.speaker for r in roles.values() if r.speaker]
    assert len(speakers) == len(set(speakers))


def test_take_voice_carries_fx():
    take = Take({"presets": ["A", "B"]}, 0.9, {"pitch": -2, "hoarse": 0.3})
    v = take.voice("medunko")
    assert v.pitch == -2 and v.hoarse == 0.3 and v.speed == 0.9 and v.base.presets == ("A", "B")
