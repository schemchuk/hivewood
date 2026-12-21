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

# Free presets: six men's voices, four women's, and one named after a person.
PITCH = {
    "Speaker_1": 95.0, "Speaker_2": 100.0, "Speaker_3": 120.0, "Speaker_4": 125.0,
    "Speaker_5": 140.0, "Speaker_6": 150.0, "Speaker_7": 200.0, "Speaker_8": 210.0,
    "Speaker_9": 230.0, "Speaker_10": 240.0, "Гаська": 220.0,
}  # fmt: skip


class Engines(voices.Engines):
    def __init__(self):
        self.fake = FakeEngine()
        super().__init__(holos=self.fake, tts_uk=self.fake)


class FakeTelegram:
    def __init__(self):
        self.audios, self.messages, self.removed = [], [], []

    def send_audio(self, chat_id, path, caption, buttons=None):
        check_question(caption, buttons) if buttons is not None else check_statement(caption)
        self.audios.append((path.name, caption, buttons))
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
    cast_file = tmp_path / "characters/cast.yaml"  # his real picks out: roles start empty
    cast_file.write_text(cast_file.read_text("utf-8").split(audition.ROLES_MARK)[0], "utf-8")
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


def test_plan_gives_unrepeated_takes_by_register():
    roles = [
        Role("bear", "Б", "рядок", register="low"),
        Role("wolf", "В", "рядок", register="low"),
        Role("bee", "Бз", "рядок", register="female", speaker="lada"),
        Role("pylyp", "П", "рядок", register="male", speaker="mykyta"),
    ]
    got = audition.plan(roles, PITCH, used={"Speaker_6"})
    assert got["bear"][0].presets() == ("Speaker_1", "Speaker_2")  # the deepest first
    assert got["wolf"][0].presets() != got["bear"][0].presets()
    assert got["bee"][0].base == {"engine": "tts_uk", "speaker": "lada"}
    assert got["pylyp"][0].base["speaker"] == "mykyta"
    assert all(len(ts) == 3 for ts in got.values())
    pairs = [audition.pair_key(t.presets()) for ts in got.values() for t in ts if t.presets()]
    assert len(pairs) == len(set(pairs))
    every = {p for ts in got.values() for t in ts for p in t.presets()}
    assert "Speaker_6" not in every and "Гаська" not in every
    female = {p for t in got["bee"][1:] for p in t.presets()}
    assert female <= {"Speaker_7", "Speaker_8", "Speaker_9", "Speaker_10"}


def test_plan_stops_when_no_pair_is_left():
    got = audition.plan([Role("a", "А", "р", register="female")], {"Speaker_7": 200.0}, set())
    assert got == {"a": []}
    offered = {"Speaker_7+Speaker_8"}
    two = {"Speaker_7": 200.0, "Speaker_8": 210.0}
    assert audition.plan([Role("a", "А", "р", register="female")], two, offered) == {"a": []}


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
    assert len(bot.telegram.audios) == 1  # one take at a time
    name, text, buttons = bot.telegram.audios[-1]
    assert name == "take-1.mp3" and text.endswith("?")
    assert buttons == [[("✅ Беру цей", "vpick:narrator.1")], [("▶️ Наступний", "vnext:narrator")]]
    assert audition.button(bot, "vnext", "narrator", message) == "Слухай."
    message = audition.load(root, "narrator").message_id
    assert bot.telegram.audios[-1][0] == "take-2.mp3"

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
    assert len(before) == 3
    monkeypatch.setattr(
        audition, "make_apart", lambda r, ids: audition.make(r, ids, engines, PITCH)
    )
    bot = Bot(root)
    message = audition.send(bot, first)
    for _ in range(2):
        audition.button(bot, "vnext", "medunko", message)
        message = audition.load(root, "medunko").message_id
    labels = [b[0][0] for b in bot.telegram.audios[-1][2]]
    assert labels == ["✅ Беру цей", "🔁 Інші три", "⏮ Знову з першого"]
    assert audition.button(bot, "vmore", "medunko", message) == "Роблю інші."
    again = audition.load(root, "medunko")
    now = {audition.pair_key(t.presets()) for t in again.takes}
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


def test_one_role_at_a_time(root):
    engines = Engines()
    audition.make(root, ["narrator", "pylyp"], engines, PITCH)
    bot = Bot(root)
    first = audition.send_next(bot)
    assert audition.load(root, "narrator").message_id == first
    assert audition.load(root, "pylyp").message_id is None
    assert audition.send_next(bot) is None  # the narrator still waits for him
    audition.button(bot, "vpick", "narrator.1", first)
    assert audition.load(root, "pylyp").message_id is not None
    assert "Пилип" in bot.telegram.audios[-1][1]
