"""Command line entry point: `hivewood`."""

import argparse
import datetime as dt
import json
import sys
from collections.abc import Sequence
from pathlib import Path

import yaml

from hivewood import __version__
from hivewood.episode import validate_path

# Pipeline steps (ADR 002). Each later task fills one in.
STEPS: dict[str, str] = {
    "monitor": "scan rising Ukrainian Shorts into research/ (T05)",
    "validate": "check an episode.yaml against the cast and scenes, and growth.yaml (T02, T26)",
    "ideas": "3 episode ideas from a research snapshot, into ideas/ (T06)",
    "script": "write one idea as episodes/<id>/episode.yaml (T06)",
    "review": "score an episode and check the content rules (T06)",
    "rework": "rewrite an episode after a reject note (T06)",
    "short": "write an episode's short version as an episode in work/<id>-short (T100)",
    "voices": "voice every line of an episode (T07)",
    "timing": "lay out lines from real audio durations (T09)",
    "render": "render the episode to MP4 with Remotion (T10)",
    "check": "check the MP4 against the output contract (T14)",
    "bot": "send private previews and handle approval buttons (T16)",
    "release": "hand the episode to postpilot as a GitHub release (T17)",
    "stats": "write stats/<video>.json for the producer and the director (T23)",
    "repack": "ask for a new YouTube title and description of a released episode (T27)",
    "reply": "ask for his reply to a viewer's comment under a released episode (T28)",
    "beats": "write the episode as the director's script/v1 into out/<id>/ (T29)",
    "assembly": "show what the shared renderer assembly draws on this machine (T32)",
    "scenes": "export every scene as a PNG for assembly into assets/scenes/ (T33)",
    "heroes": "check the heroes' rigs (characters/rig.yaml) for assembly (T34)",
    "assets": "write the reel's assets.yaml for assembly into out/<id>/ (T35)",
    "build": "make the video: director plan + assembly (T36, T96)",
    "week-plan": "plan the week as one story into episodes/week-<iso week>.yaml (T67)",
    "week-episode": "write the Sunday episode, the week's whole story of 4-6 min (T68)",
    "audition": "make up to three takes of a new voice per role and send them to him (T77)",
    "guests": "list the jar of guest heroes, or put an episode's guest into it (T81)",
}


# The steps whose one argument is an episode folder or file.
EPISODE_STEPS = ("review", "rework", "short", "voices", "timing", "check", "beats", "assets")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hivewood",
        description="Плітківці studio: research in, daily village sitcom reels out.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="STEP")
    for name, help_text in STEPS.items():
        step = sub.add_parser(name, help=help_text)
        if name == "validate":
            step.add_argument("episode", type=Path, help="episode folder or its episode.yaml")
        if name == "bot":
            bot_actions = step.add_subparsers(dest="bot_action", required=True)
            bot_actions.add_parser("run", help="poll Telegram and process decisions")
            preview = bot_actions.add_parser("preview", help="send one episode to the owner")
            preview.add_argument("episode", type=Path, help="episode folder or its episode.yaml")
        if name == "release":
            step.add_argument("episode", type=Path, help="approved episode folder or episode.yaml")
            step.add_argument(
                "--release-at",
                help="ISO 8601 release time with UTC offset (defaults to one hour from now)",
            )
            step.add_argument(
                "--confirm",
                action="store_true",
                help="confirm creating a public GitHub release after owner approval",
            )
        if name == "scenes":
            scene_actions = step.add_subparsers(dest="scenes_action", required=True)
            scene_actions.add_parser("export", help="render assets/scenes/<id>.png, once per scene")
        if name == "heroes":
            step.add_argument(
                "--write", action="store_true", help="write animation/src/heroes/rig.json first"
            )
            step.add_argument(
                "--assembly", action="store_true", help="also run `assembly check` on them"
            )
            step.add_argument(
                "--style",
                choices=("classic", "drawn"),
                default="classic",
                help="which rig to check: characters/rig.yaml or rig.drawn.yaml (T40)",
            )
        if name == "assets":
            step.add_argument("--plan", type=Path, help="the director's shotplan/v1 for the reel")
            step.add_argument(
                "--check", action="store_true", help="then run `assembly check` with the plan"
            )
        if name == "ideas":
            step.add_argument("snapshot", type=Path, help="research/YYYY-MM-DD.yaml")
        if name == "script":
            step.add_argument("ideas", type=Path, help="an ideas/*.yaml file")
            step.add_argument("number", type=int, help="which idea, from 1")
            step.add_argument("id", help="episode id, e.g. 001-short-slug")
            step.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
        if name == "week-episode":
            step.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
        if name == "week-plan":
            step.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
            step.add_argument(
                "--snapshot", type=Path, help="research/YYYY-MM-DD.yaml (default: the newest)"
            )
        if name in EPISODE_STEPS:
            step.add_argument("episode", type=Path, help="episode folder or its episode.yaml")
        if name == "rework":
            step.add_argument("note", help="what to change, in plain words")
        if name == "repack":
            step.add_argument("episode", help="released episode id, e.g. 004-20261203")
            what = step.add_mutually_exclusive_group(required=True)
            what.add_argument("--brief", help="what the new title and post aim at (<= 300 chars)")
            what.add_argument("--undo", type=int, metavar="N", help="put back what edit N replaced")
            step.add_argument("--reason", required=True, help="the numbers the change rests on")
        if name == "reply":
            step.add_argument("episode", help="released episode id, e.g. 004-20261203")
            step.add_argument("--comment", required=True, help="top-level comment (thread) id")
            step.add_argument("--said", required=True, help="the comment's text, as written")
            step.add_argument("--reason", required=True, help="why it deserves an answer")
        if name == "build":
            step.add_argument("episode", type=Path, help="episode folder or its episode.yaml")
            step.add_argument(
                "--renderer",
                choices=("assembly", "own"),
                help="who renders; default: growth.yaml `render`",
            )
            step.add_argument(
                "--style",
                choices=("classic", "drawn"),
                help="pilot build in this art, over characters/style.yaml (T39)",
            )
        if name == "audition":
            step.add_argument("roles", nargs="+", help="role ids of characters/audition.yaml")
            step.add_argument(
                "--no-send", action="store_true", help="only make the takes, send nothing"
            )
        if name == "guests":
            step.add_argument(
                "episode", type=Path, nargs="?", help="collect this episode's guest into the jar"
            )
        if name == "render":
            step.add_argument("episode", type=Path, help="episode folder or its episode.yaml")
            step.add_argument("--force", action="store_true", help="render even if cached")
        step.add_argument(
            "--root", type=Path, default=Path("."), help="repo root with characters/, scenes/"
        )
    return parser


IDEAS_DIR = Path("ideas")


def run_brain(args: argparse.Namespace) -> int:
    """The brain jobs of T06; each runs `claude -p` on the subscription."""
    from hivewood import writers
    from hivewood.brain import Brain, BrainError
    from hivewood.episode import episode_file

    brain = Brain(root=args.root)
    try:
        if args.command == "ideas":
            found = writers.ideas(brain, args.snapshot)
            out = args.root / IDEAS_DIR / f"{args.snapshot.stem}.yaml"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(yaml.safe_dump(found, allow_unicode=True, sort_keys=False), "utf-8")
            for n, idea in enumerate(found, start=1):
                print(f"{n}. {idea['title']} ({', '.join(idea['heroes'])}; {idea['source']})")
            print(out)
        elif args.command == "script":
            found = yaml.safe_load(args.ideas.read_text(encoding="utf-8"))
            print(writers.script(brain, found[args.number - 1], args.id, args.date))
        elif args.command == "review":
            verdict = writers.review(brain, episode_file(args.episode))
            print(json.dumps(verdict, ensure_ascii=False, indent=2))
            return 0 if verdict["pass"] else 1
        else:
            print(writers.rework(brain, episode_file(args.episode), args.note))
    except BrainError as e:
        print(f"hivewood {args.command}: {e}", file=sys.stderr)
        return 1
    return 0


def run_guests(episode: Path | None, root: Path) -> int:
    """T81: the jar of guests; with an episode, its guest drawn, voiced and put in the jar."""
    from hivewood import guests
    from hivewood.episode import episode_file

    try:
        if episode is not None:
            data = yaml.safe_load(episode_file(episode).read_text(encoding="utf-8")) or {}
            got = guests.collect(root, data)
            if got is None:
                print(f"hivewood guests: {episode} has no guest", file=sys.stderr)
                return 1
        jar = guests.load(root)
    except (OSError, guests.GuestError, ValueError) as e:
        print(f"hivewood guests: {e}", file=sys.stderr)
        return 1
    for g in jar.values():
        mix = "+".join(g.voice["base"].get("presets") or ())
        print(f"{g.key}: {g.name} ({g.who}; {g.look}) {g.build} voice {g.hint} [{mix}]")
    if not jar:
        print("the jar is empty")
    return 0


def run_beats(episode: Path, root: Path) -> int:
    """T29: the episode as `script/v1`, checked by the director's live clone when here."""
    from hivewood import beats
    from hivewood.brain import Brain, BrainError
    from hivewood.episode import episode_file

    try:
        path = beats.write(Brain(root=root), episode_file(episode))
    except (BrainError, ValueError) as e:
        print(f"hivewood beats: {e}", file=sys.stderr)
        return 1
    print(path)
    checked = beats.director_validate(path)
    if checked is None:
        print("hivewood beats: no director live clone here, not checked by it", file=sys.stderr)
        return 0
    ok, said = checked
    if said:
        print(said, file=sys.stderr if not ok else sys.stdout)
    return 0 if ok else 1


def run_short(episode: Path, root: Path) -> int:
    """T100: the short version for YouTube; voices, timing, build and check take its path."""
    from hivewood import short

    path = short.write(root, episode)
    if path is None:
        print(f"{episode}: no short version marked in it", file=sys.stderr)
        return 1
    print(path)
    return 0


def run_voices(episode: Path, root: Path) -> int:
    from hivewood.voices import CastError, run

    try:
        clips = run(episode, root)
    except CastError as e:
        print(f"hivewood voices: {e}", file=sys.stderr)
        return 1
    new = sum(not c.cached for c in clips)
    print(f"{len(clips)} lines, {new} synthesised, {len(clips) - new} from cache")
    stand_ins = sorted({c.who for c in clips if c.stand_in})
    if stand_ins:
        print(f"stand-in voices, not for publishing: {', '.join(stand_ins)}")
    return 0


def run_timing(episode: Path, root: Path) -> int:
    from hivewood.timing import TimingError, run

    try:
        path, timeline = run(episode, root)
    except TimingError as e:
        for problem in e.problems:
            print(f"hivewood timing: {problem}", file=sys.stderr)
        return 1
    print(f"{len(timeline['lines'])} lines, {timeline['seconds']} s -> {path}")
    if timeline["stand_in"]:
        print(f"stand-in voices, not for publishing: {', '.join(timeline['stand_in'])}")
    return 0


def run_build(episode: Path, root: Path, renderer: str | None, style: str | None = None) -> int:
    """T36: the video of a voiced, timed episode, as the daily cycle makes it."""
    from hivewood import growth
    from hivewood import style as style_mod
    from hivewood.build import make
    from hivewood.render import RenderError

    try:
        style_mod.set_pilot(style)  # every stage of this run reads the same style
        chosen = renderer or growth.load(root).render
        style_mod.require(root, style)  # a pilot with no drawn art fails now, not after `direct`
        video, failed = make(root, episode, chosen, style=style)
    except (growth.GrowthError, RenderError, style_mod.StyleError) as e:
        print(f"hivewood build: {e}", file=sys.stderr)
        return 1
    finally:
        style_mod.set_pilot(None)
    if video is None:
        print(
            f"hivewood build: assembly failed at {failed}; no video "
            "(our own render only by `--renderer own`)",
            file=sys.stderr,
        )
        return 1
    print(f"{video} ({chosen})")
    return 0


def run_render(episode: Path, root: Path, force: bool) -> int:
    from hivewood.render import RenderError, run

    try:
        video, rendered, timeline = run(episode, root, force)
    except RenderError as e:
        print(f"hivewood render: {e}", file=sys.stderr)
        return 1
    print(f"{timeline['seconds']} s -> {video}" + ("" if rendered else " (cached)"))
    if timeline["stand_in"]:
        print(f"stand-in voices, not for publishing: {', '.join(timeline['stand_in'])}")
    return 0


def run_check(episode: Path, root: Path) -> int:
    from hivewood.check import CheckError, run

    try:
        results = run(episode, root)
    except CheckError as e:
        print(f"hivewood check: {e}", file=sys.stderr)
        return 1
    for r in results:
        print(f"{'ok  ' if r.ok else 'FAIL'} {r.name}: {r.detail}")
    return 0 if all(r.ok for r in results) else 1


def run_monitor(root: Path) -> int:
    from hivewood.monitor import MonitorError, run

    try:
        path, snap = run(root)
    except MonitorError as e:
        print(f"hivewood monitor: {e}", file=sys.stderr)
        return 1
    rising = sum(bool(it.get("rising")) for it in snap["items"])
    print(
        f"{snap['videos']['found']} videos, {snap['videos']['shorts']} Shorts, "
        f"{len(snap['items'])} kept ({rising} rising), {snap['quota_units']} quota units -> {path}"
    )
    return 0


def run_bot(args: argparse.Namespace) -> int:
    from hivewood.bot import BotController, BotError, run_service
    from hivewood.telegram import Telegram, TelegramError, load_config

    try:
        config = load_config(args.root / ".env")
        with Telegram(config) as telegram:
            if args.bot_action == "preview":
                message_id = BotController(args.root, telegram, config.owner_id).preview(
                    args.episode
                )
                print(f"preview sent to owner (message {message_id})")
            else:
                print("Telegram bot running; autopilot is hidden.")
                run_service(args.root, telegram, config.owner_id)
    except (BotError, TelegramError) as exc:
        print(f"hivewood bot: {exc}", file=sys.stderr)
        return 1
    return 0


def run_audition(args: argparse.Namespace) -> int:
    """Make the takes (here, not in the bot), then send them; the bot takes his pick (T77)."""
    from hivewood import audition, voices
    from hivewood.bot import BotController
    from hivewood.telegram import Telegram, TelegramError, load_config

    try:
        made = audition.make(args.root, list(args.roles))
        for a in made:
            print(f"{a.role}: " + "; ".join(t.label() for t in a.takes))
        if not args.no_send:
            config = load_config(args.root / ".env")
            with Telegram(config) as telegram:
                bot = BotController(args.root, telegram, config.owner_id)
                audition.send_next(bot)  # one role at a time; the bot sends the rest
    except (audition.AuditionError, voices.CastError, TelegramError) as exc:
        print(f"hivewood audition: {exc}", file=sys.stderr)
        return 1
    return 0


def run_repack(args: argparse.Namespace) -> int:
    """Only the request; the service's worker writes, asks him and releases (T27)."""
    from hivewood import repack

    try:
        if args.undo:
            edit = repack.undo(args.root, args.episode, args.undo, reason=args.reason)
        else:
            edit = repack.ask(args.root, args.episode, brief=args.brief, reason=args.reason)
    except repack.RepackError as exc:
        print(f"hivewood repack: {exc}", file=sys.stderr)
        return 1
    print(edit.release_tag)
    return 0


def run_reply(args: argparse.Namespace) -> int:
    """Only the request; the service's worker writes, asks him and releases (T28)."""
    import datetime as dt

    from hivewood import reply

    try:
        asked = reply.ask(
            args.root,
            args.episode,
            comment=args.comment,
            said=args.said,
            reason=args.reason,
            today=dt.datetime.now(dt.UTC).date(),
        )
    except reply.ReplyError as exc:
        print(f"hivewood reply: {exc}", file=sys.stderr)
        return 1
    print(asked.release_tag)
    return 0


def run_release(args: argparse.Namespace) -> int:
    from hivewood.release import AlreadyReleased, ReleaseError, hand_over

    try:
        if not args.confirm:
            raise ReleaseError(
                "creating this public GitHub release requires --confirm after Volodymyr's OK"
            )
        out = hand_over(args.episode, args.root, release_at=args.release_at)
        if not any(version.fresh for version in out):
            tags = ", ".join(version.tag for version in out)
            raise AlreadyReleased(f"release {tags} already exists; refusing to publish twice")
    except ReleaseError as exc:
        print(f"hivewood release: {exc}", file=sys.stderr)
        return 1
    for version in out:
        print(f"{'created' if version.fresh else 'already out:'} GitHub release {version.tag}")
        if version.copy is not None:
            print(f"copied to {version.copy}")
    return 0


def _place_problems(episode: Path, root: Path) -> list[str]:
    """Places rotate (T84): an episode dated from the rule on is not at the place of either
    of the two episodes before it."""
    from hivewood import places
    from hivewood.episode import episode_file

    data = yaml.safe_load(episode_file(episode).read_text(encoding="utf-8"))
    return places.problems(root, data) if places.checked(data) else []


def run_validate(episode: Path, root: Path) -> int:
    from hivewood import growth
    from hivewood.episode import World

    try:
        heroes: set[str] | None = set(World.load(root).heroes)
    except (OSError, ValueError, yaml.YAMLError):
        heroes = None  # validate_path names the broken cast or scenes
    levers = growth.check(root, heroes)
    errors = validate_path(episode, root)
    if not errors:
        errors = _place_problems(episode, root)
    for problem in levers:
        print(problem, file=sys.stderr)
    for error in errors:
        print(f"{episode}: {error}", file=sys.stderr)
    if levers or errors:
        return 1
    print(f"{episode}: ok")
    return 0


def run_assembly() -> int:
    """T32: the assembly clone, its contracts and what its adapter draws."""
    from hivewood.assembly import LISTS, Assembly, AssemblyError

    try:
        found = Assembly()
        caps = found.capabilities()
    except AssemblyError as e:
        print(f"hivewood assembly: {e}", file=sys.stderr)
        return 1
    print(f"assembly {found.home}: adapter {caps.adapter}")
    for name in LISTS:
        print(f"{name}: {', '.join(getattr(caps, name))}")
    return 0


def run_heroes(root: Path, write: bool, with_assembly: bool, style: str = "classic") -> int:
    """T34: the rigs agree with the SVGs, the cast, rig.json and (asked) assembly."""
    from hivewood import heroes
    from hivewood.assembly import Assembly, AssemblyError
    from hivewood.episode import World

    try:
        drawn = style == "drawn"
        if write:
            print(heroes.write(root, drawn))
        cast = set(World.load(root).heroes)
        found = heroes.problems(root, cast, drawn)
        if not found and with_assembly:
            found = heroes.check_with_assembly(root, Assembly(), drawn)
    except (heroes.HeroError, AssemblyError, OSError, ValueError, yaml.YAMLError) as e:
        found = [str(e)]
    for problem in found:
        print(f"hivewood heroes: {problem}", file=sys.stderr)
    if found:
        return 1
    rig = heroes.load(root, style == "drawn")
    checked = " and assembly check" if with_assembly else ""
    print(f"heroes ok{checked}: {', '.join(rig.heroes)} (adapter {rig.adapter})")
    return 0


def run_assets(episode: Path, root: Path, plan: Path | None, check: bool) -> int:
    """T35: the reel's assets.yaml; with --check, assembly judges it against the plan."""
    from hivewood import assets
    from hivewood.assembly import Assembly, AssemblyError
    from hivewood.heroes import HeroError
    from hivewood.scenes import SceneError

    if check and plan is None:
        print("hivewood assets: --check needs --plan", file=sys.stderr)
        return 2
    try:
        path, lost = assets.write(root, episode, plan)
        for text in lost:
            print(f"hivewood assets: sound {text!r} fits none of ours, left out", file=sys.stderr)
        if check and plan is not None:
            Assembly().run("check", str(plan.resolve()), str(path.resolve()))
    except assets.AssetsError as e:
        for problem in e.problems:
            print(f"hivewood assets: {problem}", file=sys.stderr)
        return 1
    except (AssemblyError, HeroError, SceneError, OSError, ValueError, yaml.YAMLError) as e:
        print(f"hivewood assets: {e}", file=sys.stderr)
        return 1
    print(f"{path}{' (assembly check ok)' if check else ''}")
    return 0


def run_scenes_export(root: Path) -> int:
    """T33: every scene of scenes/scenes.yaml as a still image for assembly."""
    from hivewood.scenes import SceneError, export

    try:
        written = export(root)
    except SceneError as e:
        print(f"hivewood scenes: {e}", file=sys.stderr)
        return 1
    for path in written:
        print(path)
    return 0


def run_stats(root: Path) -> int:
    from hivewood.export import export
    from hivewood.stats import AnalyticsError, YouTubeAnalytics

    api = YouTubeAnalytics(root)
    try:
        result = export(api, root)
    except AnalyticsError as e:
        print(f"hivewood stats: {e}", file=sys.stderr)
        return 1
    finally:
        api.client.close()
    for episode, reason in result.skipped.items():
        print(f"skipped {episode}: {reason}", file=sys.stderr)
    print(f"{len(result.written)} files -> {root / 'stats'}")
    return 0


def run_week_plan(args: argparse.Namespace) -> int:
    """The week of `--date` planned as one story (T67); the cycle does it on Mondays."""
    from hivewood import week
    from hivewood.brain import Brain, BrainError

    if (found := week.path(args.root, args.date)).is_file():
        print(f"hivewood week-plan: {found} already exists", file=sys.stderr)
        return 1
    snapshot = args.snapshot
    if snapshot is None:
        snaps = sorted((args.root / "research").glob("????-??-??.yaml"))
        if not snaps:
            print(
                "hivewood week-plan: no research snapshot, run `hivewood monitor`", file=sys.stderr
            )
            return 1
        snapshot = snaps[-1]
    try:
        plan = week.plan(Brain(root=args.root), snapshot, args.date)
    except BrainError as e:
        print(f"hivewood week-plan: {e}", file=sys.stderr)
        return 1
    print(f"{plan['week']}: {plan['question']}")
    for moment in plan["moments"]:
        print(f"{moment['n']}. {moment['day']}: {moment['title']} ({', '.join(moment['heroes'])})")
    print(week.save(args.root, plan))
    return 0


def run_week_episode(args: argparse.Namespace) -> int:
    """The Sunday episode of the week of `--date` (T68); the cycle writes it on Saturday."""
    from hivewood import sunday
    from hivewood.bot import QueueStore
    from hivewood.brain import Brain, BrainError

    found = sunday.existing(args.root, args.date + dt.timedelta(days=6 - args.date.weekday()))
    if found is not None:
        print(f"hivewood week-episode: {found} already exists", file=sys.stderr)
        return 1
    states = {str(i.get("episode")): str(i.get("state")) for i in QueueStore(args.root).all()}
    try:
        path = sunday.write(Brain(root=args.root), args.date, states)
    except (BrainError, sunday.SundayError) as e:
        print(f"hivewood week-episode: {e}", file=sys.stderr)
        return 1
    episode = yaml.safe_load(path.read_text(encoding="utf-8"))
    for part, lines in sunday.parts(episode):
        print(f"{part['kind']:8} {part['title']} ({part['scene']}, {len(lines)} lines)")
    print(f"~{episode['estimate_s']:.0f} s: {path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "validate":
        return run_validate(args.episode, args.root)
    if args.command == "monitor":
        return run_monitor(args.root)
    if args.command == "bot":
        return run_bot(args)
    if args.command == "stats":
        return run_stats(args.root)
    if args.command == "release":
        return run_release(args)
    if args.command == "repack":
        return run_repack(args)
    if args.command == "reply":
        return run_reply(args)
    if args.command == "assembly":
        return run_assembly()
    if args.command == "scenes":
        return run_scenes_export(args.root)
    if args.command == "heroes":
        return run_heroes(args.root, args.write, args.assembly, args.style)
    if args.command == "assets":
        return run_assets(args.episode, args.root, args.plan, args.check)
    if args.command == "beats":
        return run_beats(args.episode, args.root)
    if args.command == "short":
        return run_short(args.episode, args.root)
    if args.command == "voices":
        return run_voices(args.episode, args.root)
    if args.command == "audition":
        return run_audition(args)
    if args.command == "guests":
        return run_guests(args.episode, args.root)
    if args.command == "timing":
        return run_timing(args.episode, args.root)
    if args.command == "check":
        return run_check(args.episode, args.root)
    if args.command == "render":
        return run_render(args.episode, args.root, args.force)
    if args.command == "build":
        return run_build(args.episode, args.root, args.renderer, args.style)
    if args.command in ("ideas", "script", "review", "rework"):
        return run_brain(args)
    if args.command == "week-plan":
        return run_week_plan(args)
    if args.command == "week-episode":
        return run_week_episode(args)
    print(f"hivewood {args.command}: not built yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
