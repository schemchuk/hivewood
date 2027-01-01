# STATUS

Handoff for the next session (updated 2026-12-10).

## Current handoff (2026-12-11)

- **T104 merged (#169, his word 2027-01-01):** every script prompt shows 12 replies of the heroes
  of the Енеїда (brain pin 18642a7). Only shown, F33 stays. Bot restarted on it 2027-01-01 13:12.
  **Next:** the first script with them is 036; after about ten reels count the `folk:` marks
  (024-035 have none).

- **T103 merged (#167, #168; producer T53, his word 2026-12-27, F31):** no new music for each
  reel. Four melodies (`generated/music/playful-1..4`, the beds of 027-030) play in turn, Sunday
  takes those of its week; new moods are made only from credits left in the last 3 days of the
  credits' month (`leftover.py`). Shares: Hivewood 60%, history-en 30%. Checked: 030 rendered
  again with `playful-1`, 0 credits. **Next:** 031 on 2026-12-28 plays `playful-1`; the Sunday
  episode of 2027-01-03 plays its week's; from 2027-01-08 look for "new melody" in the journal.
  Sounds are never saved on (his word): 13 205 credits left until 2027-01-10, the four long
  reels took about 770 each, so 14 more need about 10 700.

- **T100 merged (#162-#165, his word 2026-12-27, F10, ADR 010):** every reel has two versions
  of one script: 20-30 s for YouTube (`reel/<id>-short`), 62-90 s for TikTok, Facebook and
  Instagram (`reel/<id>`). One preview shows both, his one "так" releases both; `stats/`, edits
  and replies go by the short one; Sunday is told from the short ones. The Sunday release now
  carries the Ukrainian pair (postpilot would have refused it). Checked on a trial pair of 030
  (27.8 s, no ElevenLabs credits), not live yet: the first real pair is 031.
  **Next (acceptance):** on 2026-12-28 at 08:00 the preview of 031 has both parts; after
  18:00 both releases are out and postpilot took them; on 2027-01-02 the Sunday script fits
  4-6 min. Seen on the trial: while the narrator speaks of Опанас, the shot shows Степан.

- **T102 merged (#166, his word 2026-12-27):** releases are copied to `YouTube/` (short),
  `TikTok/` and `Instagram/` (long; Facebook takes the same file) in his send folder, nothing
  lies in the folder itself. The 30 old files are in `Instagram/`; the trial short of 030 is in
  `TikTok/` at his ask. **Next:** after 18:00 on 2026-12-27 reel 030 (one version) is in all three.

- **T101 built (his word 2026-12-27, F17):** the daily report is conclusions from `stats/`
  (`verdict.py`), the weekly note is kept, not sent. Next: his eye on the one of 2026-12-28.
- **T99 built (his word 2026-12-27):** the week's plan is asked twice and until Wednesday (one
  failure on 2026-12-21 cost the first Sunday episode); copies by platform, see T102.

- **T98 merged (#159, his word 2026-12-26):** a note on the picture keeps the text; a failed
  rework never drops his reel; no `insert` shots, no empty frames, the speaker is seen; fps
  slack 0.05. Seen on a test render of 029; the preview he has (206) is older: "🔁 Перезібрати".
  Owed by assembly: captions cover faces in medium and full shots.

- **T97 built (his word 2026-12-26):** the service runs niced, at most half the laptop's CPU,
  after the desktop stopped answering clicks during a render. The cause is not proven; `atop`
  now records every 20 s: read it on the next freeze.

- **T96 built (his word 2026-12-25, F39):** when assembly fails nothing else is rendered. The
  episode waits (queue state `building`, job in `work/build/`), he gets "🔁 Зібрати ще раз" /
  "🧩 Запасна збірка", assembly tries hourly and he is reminded after every three further
  failures. Every preview has "🔁 Перезібрати", also after approval, until release. Not seen
  live yet: the next failure or rebuild tap. Next: watch 028.

- **T94 built (his word 2026-12-25, F16):** a failed release is retried (three uploads per tick,
  every 15 min, into the next day), a leftover draft is replaced, `gh`'s error is in the journal,
  and he is told on the third failed tick.
- **T95 built (his word 2026-12-25):** the bot hears him while it builds or releases: taps are
  handled at once in the poller, the clock's work runs beside it (`locks.py`); a refused button
  answer no longer replays the tap for ever; edit and reply releases log `gh`'s error. Next:
  watch 028, the first script written to length from the start.

- **T91, T92 built:** a long reel is about 20 MB. Uploads to Telegram may stall for 120 s, not
  10, and carry the video's size and a frame, or Telegram shows a square. A plain message to the
  bot is kept in `work/queue-notes/loose.txt` and answered. 027 was rebuilt through assembly
  (88.6 s, tempo 1.075, no word cut).

- **T90 built (his word 2026-12-25, F10):** a finished script is never cut. A reel a little off
  62-90 s is voiced again at its own `tempo` (0.92-1.1); scripts are counted while written, at
  the voices' real 2.1 words per second. 027 was rewritten from 28 s to the new length. Next:
  watch 028, the first script written to length from the start.

- **T89 built (his word 2026-12-25):** one sound ElevenLabs did not make sent 027 to our
  fallback render. Now a missing sound is asked for twice, then left out of its shot and named
  in the preview; the assembly path gets two tries before our render. This replaces T82's stop.

- **T88 built (his word 2026-12-25, F32):** the narrator speaks as often and as long as the
  story needs; only his first line (the hook, ~5 words) and the last line (the sum-up) are
  fixed. Heroes take 8-16 lines. Next: watch 028: does the narrator make the story clearer,
  not retell it.

- **T87 built (his pick 2026-12-25, F10):** reels are 62-90 s, so TikTok's Creator Rewards
  (videos over 1 minute) count them; timing and check refuse anything shorter. Episode 027
  was written under the old 10-30 s. Next: watch the first long script (028): do the heroes
  carry 65-80 s, does the Sunday episode still fit 4-6 min with longer moments.

- **T86 built (his word 2026-12-24):** Степан wears a grey coverall and a dark moustache, so he
  is not taken for Опанас. Guests of his build are repainted from his old look, frozen in
  `art/drawn/bases/`. Next: his eye on the next reel with Степан.

- **T85 built (his button 2026-12-23, F38):** a new place drawn by need. A script may give one
  `new_place` (`key`, `name`, `look` in English, `instead`: a listed place to fall back to) with
  `scene` set to the key. The cycle draws it first, before the voices, in a niced child process
  on our own computer (Stable Diffusion 1.5 + IP-Adapter, his pictures as the style,
  `place_engine.py`, ~10 min; SDXL was tried and cannot run here: no bfloat16 in this CPU, it
  swapped and did not finish one step in 8 min), sets it
  on the 1080 x 1920 canvas (`place_art.py`, shared with `tools/drawn_locations.py`), lists it
  in `scenes.drawn.yaml` with its own rights and commits it with the episode; later scripts
  take it by id. A failing drawing gives the episode `instead`, no stop. The preview names the
  new place (or the failure) first. Next: his eye on the first reel with a new place.

- **T84 built (his button 2026-12-23, F38):** places rotate. `places.py`: an episode does not
  take the place of either of the two episodes before it (a time of day is the same place:
  `hata-dawn` is the хата; the sample and Sunday episodes do not count). The script and
  rework jobs are told the places taken and go back if they take one; `hivewood validate`
  refuses it for episodes dated from 2026-12-24 (released reels are not re-checked). The
  week plan gives each moment a `scene` and spreads the days (Monday after the last two
  episodes made). Next: T85, his pick of the engine.

- **T83 built (his word 2026-12-23, F37):** free cast. `growth.yaml` keeps only
  `cast.max_on_stage: 4` (the stage); `political`, `regulars`, `cast.always/core/
  two_out_of_4/away` are lifted and refused by name if they come back. `mix.py` is the stage
  limit only (`mix.Stage`): ideas, scripts, reworks and the week plan go back only for more
  than 4 heroes; the prompts offer the whole cast on equal terms, political or plain by the
  story. Dry build (no release): a script with Пилип and Бзинька at the apiary went through
  assembly (13.8 s, both drawn and voiced, five ElevenLabs sounds and a bed). Lesson: assembly's
  ElevenLabs quota knows only this checkout's folder, so a worktree build makes no sounds; dry
  builds run with `--root` this checkout. Next: T84.

- **T82 built (2026-12-23):** the plans of 023-025 had Ukrainian shot sounds ("тихий тріск
  печі"), which assembly's `sound_id` spells empty, so its check refused and the build fell
  back to our render with only a log line. Now a plan sound that spells no id or that
  ElevenLabs did not make stops the build at stage `sounds`, naming each text
  (`build.unplayable_sounds`), before assets and render; the preview's fallback note says it.
  The director's prompt was fixed in its T29 (live clone 031edde). Test: the real 025 plan.
  Next: the next daily build goes through assembly with English sounds.

- **T81 built (his word 2026-12-21, F36) (#138):** guest heroes by need, kept in a jar. A script may
  give one `guest` (key, name, who, look, and parts from fixed lists: build man/woman, hair,
  hat, beard, clothes colours, voice hint). `hivewood.guests` draws it from Степан's or
  Одарка's drawn art repainted with a hat and a beard over the head (`guest_art.py`), on that
  villager's rig, with a HolosTTS mix of two presets no base has and no role or guest has as a
  pair (`work/audition/presets.json` is needed). It goes into `characters/guests.yaml` and
  `art/drawn/guests/` when the script is written, committed with the episode; the rig, voices,
  names, director and episode check read the jar; a later script brings a guest back by its
  key (the writer is told the jar). One guest per reel (the Sunday episode keeps the week's). Our own render draws a guest in its own art on its
  villager's rig (the json holds no guest). `hivewood guests [episode]` lists the jar or collects a
  hand-written episode's guest. Checked: a trial guest passed the real `assembly check`.
  Next: his eye on the first reel with a guest.
- **Guest faces (his word 2026-12-21):** a new guest also gives `skin` (light, pale, ruddy, tan,
  dark), `nose` (plain, button, potato, long, hooked), `brows` (plain, bushy, arched, frown,
  raised, none), `eyes` (plain, small, big, sly), `mark` (none, freckles, rosy, wrinkles,
  glasses, mole); `guest_art.face_svg` draws them over the villager's front and side face,
  keeping the eye and mouth groups the rig moves. Jar guests from before keep the villager's
  face (`plain`). Checked: tests, and a sheet of 8 guests rendered in Chromium.

- **T80 built (his word 2026-12-21, F34):** Пилип, Бзинька, Медунко, Сірий, Колючка are
  heroes of Плітківці (`cast.yaml` `heroes`, character of spec 3.2, nobody's кум); their voice
  is the audition role of the same key (a hero with no `voice` of its own takes its role's).
  Their drawn sheets and rigs came from the factory (`art/drawn/heroes/`, `rig.drawn.yaml`,
  assembly check passes for all eleven); drawn only, no classic art. Бзинька is `kind: flyer`
  (no legs, `fly` bob, wings on their own `flap` loop); our fallback render flies her across.
  Пилип's `typing` stayed behind (assembly does not draw it); Медунко's walk got one lift of 3
  instead of 4 (our check wants four distinct phases); the factory SVGs' ground shadow is now
  a `shadow` group. Eight places (`apiary`, `queen-lab`, `wintering-cellar`, `workshop`,
  `veranda`, `pylyp-hut`, `honey-stall`, `den`) in `scenes.drawn.yaml`, several layers each.
  The ideas and script prompts know them; the mix is unchanged (core rule and stage cap hold).
  Next: his eye on the first reel with them, then T81.

- **T78 built (his word 2026-12-21, F32):** the off-screen narrator. A line `who: narrator`
  (the `roles.narrator` voice he picked at the audition, T77): line 1 is his (who, where,
  what is going on; it is the hook line too), the last line is his (the sum-up), at most one
  bridge in the middle (`episode.narration`, checked on every new script and rework when the
  cast has the role; released reels are not re-checked). No `action`, `enter`, `exit`,
  `flavour`; not counted among the heroes on stage (the mix), the кум check skips him. The
  director gets him in the cast as "голос за кадром"; the plan is then rewritten so he is
  always `off_screen` (`beats.voice_over`); his assets voice entry has no `who`, `pose`,
  `mouth` (assembly's narrator off screen); our fallback render captions him and draws
  nobody. The Sunday episode keeps the reels' narrator lines and may add his in bridges.
  All six voices picked in the bot 2026-12-21. Next: his ear on the first narrated reel,
  then T80, T81.

- **T77 built (his word 2026-12-21, F35):** a second voice engine `tts_uk` (licences checked,
  commercial use allowed; the vocoder's training audio is private) and `hivewood audition`:
  three takes per role (narrator, Пилип, Бзинька, Медунко, Сірий, Колючка) from voices nobody
  uses, sent to him in the bot; his pick lands in `cast.yaml` `roles`. A cast check refuses two
  voices on one base and his clone outside Опанас.
  First audition sent 2026-12-21 19:40 (all six roles, three takes each; #134 fixed the pair
  plan: only 27 HolosTTS presets, one named after a person and never offered). Waiting for
  his picks in the bot; each pick commits `content: voice for <role>`. Next: T78.
  His word 2026-12-21: one role and one take at a time (#135): a take comes alone with
  "✅ Беру цей" / "▶️ Наступний", the next role only after his pick. The first narrator pick was
  reverted at his word (d43b5a9); the narrator was sent again 19:50, the rest wait their turn.
  Lesson: the bot commits content into whatever branch the checkout is on; write code in a
  separate worktree (`git worktree add ../hivewood-wt <branch>`), never switch the bot's checkout.

- **T79 built (his word 2026-12-21, F33):** heroes improvise. `characters/flavour.yaml` has no
  60 % / 30 % shares: Опанас says at least one `his` line in a reel he speaks in, the others
  speak freely; sources, мат and the edge limit are still checked (`writers.Rules`). The
  script, rework and week-episode prompts put a clear story first, a saying only where it
  fits; the review's flow mark is `flow/2` (a viewer with no context follows the story).
  Next: T77 (voices), then T78, T80, T81.

- **T74 built (his word 2026-12-19) (#129):** the bot held 1.4 GB in swap all day because the
  daily build voiced lines in its own process (HolosTTS + torch stayed after the build). The
  cycle now voices in a spawned child (`voices.run_apart`), which gives the memory back.
  Bot restarted 2026-12-19. Check after the next daily build: `systemctl --user status
  hivewood` shows memory in tens of MB, not GB.

- **T75, T76 built (his word 2026-12-20) (#130, #131):** no more old synthesized sounds
  (`sfx.py` gone, in assembly's reels and our fallback render) and no list of sounds: the
  director and the writers name any sound in English words, ElevenLabs makes it once into
  `generated/sfx/` (tuned prompts for common ids in `sounds/eleven.yaml`); not made: the reel
  goes without it. The music bed is louder: `gain_db -6`, `duck_db -4` (was assembly's -18 /
  -10, ~29 dB under a line; now ~11 dB). Measured: a bed ~12.5 credits/s, a sound ~10/s.
  The twenty catalogue sounds were made by hand on 2026-12-20. Next: his ear on the next reel.
  pytest now keeps only failed tests' tmp folders (`/tmp` filled up again that day).

- **T73 built (his word 2026-12-18, producer T49, assembly T23) (#128):** ElevenLabs gives
  sound and music only, by Hivewood's quota (`producer eleven`, 30% of the month). The director
  may plan eleven new sounds (`sounds/eleven.yaml`: steps, hooves, tail-swish, rooster, ...);
  the build makes a planned one once with `assembly sfx` into `generated/sfx/` of the checkout
  (reused with no call; a reel's copy says 0 credits, so the producer counts the call once), and
  every reel's music bed with `assembly music` in `out/<id>/generated/music/`. No key, no quota,
  a refusal: the sound's fallback from the nine, or no music; the build goes on. Voices
  untouched. His key is in the checkout's `.env` (2026-12-18 21:06); the next daily build
  (021) makes the first music bed: check `out/021-*/generated/music/bed.gen.json` (credits,
  `credits_measured`) and that the preview has music. Watch: a ~60 s bed at assembly's guessed
  20 credits/s is ~1200 credits, so the quota (11960) covers about ten beds a month.

- **T72 built (his word 2026-12-18, "чорт нікому не кум") (#126):** in 019 Одарка's bare
  "А мир же, куме!" read as said to the чорт. Now a кум's "куме" / "кумо" names the one it is
  said to in the same line ("куме Степане", "куме Опанасе", "кумо Одарко"), else the line goes
  back to the writer. Released 002-004, 010, 019 have bare calls; 020 is clean. Bot restarted.

- **T71 built (his word 2026-12-17):** every bot message that waits for him ends in a question
  with 2-4 answer buttons; a vague one is refused before it is sent (`telegram.check_question`).
  A reject offers three usual reasons and "✍️ Своїми словами"; his words still work: the next
  message after a reject, or a reply to the preview. Next: his first reject by button.

- **T68 built (his "так" 2026-12-15, spec F19):** the Sunday episode. On Saturday after the
  release the cycle writes the week's long script (`hivewood week-episode` by hand): an
  opening, every released reel of the week as a moment (lines kept verbatim, by the code), a
  bridge between every two moments, a finale; new lines through the reel's authenticity checks;
  4-6 minutes counted before voicing (0.09 s a character, the reels' own seconds). It is
  `episodes/<NNN>-<Sunday>/` with `format: long` and `parts`, Sunday's slot. Built like a reel:
  beats per part (a moment keeps its reel's beats), the director in `lively-comedy-long` with
  `--reuse` of each reel's plan (director T27), each shot drawn in its part's scene (`place`),
  assembly; checked at 240-360 s. Preview Saturday as a smaller copy (Telegram's 50 MB), his
  "так" before Sunday's release; released with `"format": "long"` (postpilot T40), chapters in
  the description, YouTube only. A failure is told once and Sunday takes a reel; a reject drops
  it. `stats/v1.3` (producer T43, director #48) carries `format` and `watch_minutes`.
  Live dry run 2026-12-16 (scratch copy, not released): this week's 016-018 as moments of a
  fake W51 plan; the writer passed on its first answer (9 parts, 74 lines, ~337 s counted), voiced
  305 s; a moment takes its reel's own clips (else the director's kept shots miss a line by
  0.25 s); director `lively-comedy-long` with three `--reuse` passed, 88 shots in 7 scenes, a
  break at 138 s; assembly rendered 306.7 s, 80 MB, `check` passed; preview copy 37 MB.
  Next: the first planned week (2026-12-21..27); its Sunday episode on 2026-12-27.

- **T67 built (his "так" 2026-12-15, spec F19):** a week is one story. On Monday, before the
  day's idea, the cycle plans the week (`hivewood week-plan` by hand): the question, the heroes
  with what each wants and hides, six moments Monday-Saturday, the finale kept for Sunday, in
  `episodes/week-<YYYY>-W<ww>.yaml`, checked against the mix moment by moment. The ideas job
  gets the day's moment; the episode names it (`week`, `moment`); a day whose reel was dropped
  or never written is marked `left` on its moment. The daily report says "🧵 тиждень: <питання>,
  момент n з 6". A failed plan leaves the day's reel alone. Next: the first Monday after merge
  (2026-12-21) has a plan; the running bot (up since 2026-12-15) takes T67 at its next restart.
  T68 waits (checked 2026-12-16): director T27 is written, not built; postpilot holds two T40s,
  the merged one is the TikTok fix (#115), the long-video T40 is still only written (#114).

- **T70 done, accepted by him 2026-12-16 ("приймаю", looked at the sheets) (#122):** the чорт and
  Гнідко no longer carry photo faces (they read as Putin and Lavrov: a TikTok strike risk); their
  heads are vectors in the heroes' style, caricature traits only. A test keeps `<image` out of
  every hero SVG. Left to watch: the next political episode on TikTok has no photo face.

- **T69 built (his "так" 2026-12-15):** 017 stopped the cycle at 19:08: approved before T64's pose
  check, refused at release. Now an approved, unreleased episode must pass today's style in CI,
  and the release fits a pose the hero lacks (`talking`) instead of stopping.

- **T65 built (the producer's finding 2026-12-15):** `stats/` named no plan (`plan_id: null`), so
  the director learned nothing from our numbers. The export now writes the `id` of
  `out/<episode>/shotplan.json` (013 onward); no plan or a broken one gives `null` with a warning.

- **T64 built (the producer's finding 2026-12-15):** 017 fell back to our render twice, the
  writer gave Гнідко `shrug`, which his drawn rig lacks. The episode check now reads the rig the
  release draws with and the writer sees each hero's own poses, so such a line goes back to it.

- **T63 built (his word 2026-12-15):** heroes are no longer all "куми": Опанас is Одарка's husband,
  Степан their кум; the чорт, Гнідко and Гриць Якович use names (checked in code). A core hero out
  of two episodes in a row comes back (`growth.yaml` `cast.away`), so Степан is back in the frame.

- **T59 built (2026-12-12, his word "створи нормальний цикл роботи"):** the cycle built the day's
  reel again every 15 minutes until release, each time with beats and the director on Claude; that
  drained Claude's limit (16:20-18:10 our fallback render) and released a reel he had not seen.
  Now a reel is built once; only a fallback build gets assembly again, and only before the preview.

- **T49 accepted (his word 2026-12-11, "приймай"):** the drawn style is the release. The released
  013 came from our own render (Claude logged out), so the assembly path's first daily reel is
  still to come.

- **T58 built (his word 2026-12-11):** heroes come and go when the story needs it, never in step;
  the writer is told to stage like a feature film and keep a question open till the turn. Lines
  take `enter` / `exit`; the director walks only those heroes; our own render does the same.
  Next: his look at the next daily reel.

- **T57 done (#105, 2026-12-11, his word "бери усі три"):** when Claude Code is logged out or out of
  its limit, the daily cycle sends him one Telegram line a day (marker `work/telegram/claude-blocked-<day>`)
  and goes on with our fallback render. Found 2026-12-11: logged out 16:04-20:18, nothing reached him.
  The same evening 013 released on time (18:04 Berlin) but postpilot failed it on one GitHub read;
  fixed there (postpilot T37, T38).

- **T55 built (assembly `349a0e2`, director `9b7f3cb`):** episode 013 built again through assembly with
  no fallback; the drawn script asks the director for walks in and out, `acts` carry `from`/`to` for
  every hero (Гнідко too); чорт's trident follows `arm-back`, both tails `own: swish` in `assets.yaml`
  and the own render; a `--style classic` build of 004 through assembly passes `hivewood check`.
  His "так" came (Telegram 12:49): Гнідко now walks four-beat in all three views (each leg a quarter
  cycle after the one before; `assembly check` ok). **Accepted by him 2026-12-11 ("ок", watched 013): T55 done.** T44 accepted too.

- **T49 built (his word 2026-12-11: "бери т49"):** `characters/style.yaml` now `drawn` for heroes and
  scenes; rollback = one word. 519 tests green. Next: the live checkout takes it on merge, the next
  daily reel is the first in the drawn style (watch for `render.fallback.txt`), then his look.
  Episode 013 (approved, `tavern`) validates under drawn; old released ones with `fence`/`hut` do not.

## Earlier handoff (2026-12-10)

- **T47 and T48 closed (his word 2026-12-11; T48's sit and head turn reworked the same day):** `wave`, `sit`, `carry`, `look_around`,
  `hands_on_hips`, `head_shake` as `cycles` in `rig.drawn.yaml` for all humans (Гнідко: only
  `head_shake`), own render `moves.ts`, sheet and clip `art/drawn/sheets/opanas-moves.*`, and
  `hivewood heroes --style drawn --assembly`. On his word: `sit` bends at the knees (legs cut at the
  knee), the head really turns (`turn`), the shadow stays on the ground. Assembly T16 (#38) merged,
  draws the same; its check passes. Accepted by him 2026-12-11. Pull the live assembly clone. Next: T43 pilot look, then T49.

- **T47 done, accepted 2026-12-11 (his word: make the locations):** sixteen new scene ids (river, well, fence in four
  times of day; tavern, garage, forge, fair) made from his own pictures, `tools/drawn_locations.py`, sheet
  `art/drawn/sheets/locations.png`, twenty ids in `scenes/scenes.drawn.yaml`. One layer each (no
  parallax yet). **The хата replaced too (his word 2026-12-11):** now his four pictures like the rest, my
  hand-drawn four layers and `tools/drawn_hata.py` removed. Accepted by him 2026-12-11 ("close T47"). Done.

- **T44 built (his word 2026-12-10: draw them in every view for walking):** Степан, Одарка and Гриць Якович
  in front, side and back views (`tools/drawn_humans.py`, sheets `art/drawn/sheets/<id>-views.png` and
  `<id>.png`), rigged with a walk per view, Гриць with `holds` (his stick). Accepted by him 2026-12-11 (he looked at the six sheets).

- **T45 and T46 done, accepted by him 2026-12-11 (чорт and the horse; the backs of the heads are still drawn by me, no sheet has them)** — built (his word 2026-12-10: draw чорт and Гнідко in every view):** `tools/drawn_creatures.py`,
  sheets `art/drawn/sheets/chort-views.png`, `hnidko-views.png`. The rig now knows `kind: quadruped`, a
  hero's own `parts` and `points` (a tail's pivot). His word 2026-12-11: the faces did not look like his sheets, so they are now cut straight from them (`tools/drawn_faces.py`, run with `python3`: Pillow; background removed, embedded in `head`): чорт front has three of the sheet's expressions, the side views use the sheets' three-quarter heads; the backs are still redrawn. He also had the horse's blanket (shirt, sash) removed. Weak spots, honest: Гнідко's body is boxy and his
  front view is stiff; чорт's trident stands planted (does not swing with the walk); the tail has no
  animation of its own while standing (assembly T17); `assembly check` passes but drawing a quadruped
  waits for assembly T18. Accepted.

- **His word (2026-12-10): no crab walks.** Heroes walk forward, back, left and right, never sideways
  facing the viewer. Done in order: director T19 (`from`/`to` in `moves`, merged), assembly T20 (`facing`
  and `views` in `assets/v1.5`, merged `392df42`), here **T53** (Опанас side and back views,
  `art/drawn/sheets/opanas-views.png`, accepted by him). **T54 done**: the plan's `from`/`to` go into
  `acts`, the own render draws the side view when he walks in and out, the pilot built again
  through both renders (clips and `pilot-walk-compare.png` in `art/drawn/sheets/`): no crab walk
  in either. Опанас's views, walk and both pilot clips are accepted by him (his word, said again 2026-12-11). Noted: the renders are not pixel-equal (different framing), the walk numbers are
  the same (test); the director's last pilot shot walks `left` to `center` in 1 s where an exit
  was meant (director craft). Other heroes (T44-T46) come with their views.

- **T52 done (#77, 2026-12-10):** `--avoid` = the director's shot vocabulary minus `assembly
  capabilities --json`; `--moves` (drawn only) = the drawn rig's moves that assembly lists in
  `movements`; `classic` command line unchanged. Assembly is opened before the director; with
  `drawn` and an assembly with no matching movement the build fails at stage `assembly` by name.
- **T43 second half run through assembly (2026-12-10, PR for `feat/T43-via-assembly`):** the
  whole path works (beats, director with `--moves walk`, assets v1.5, `assembly render`, status
  ok); clip `art/drawn/sheets/pilot-opanas-u-khati-assembly.mp4`. **What is missing, written, not
  worked around:** (1) the walk does not cross the frame: assembly T14 (merged) takes `from`/`to`
  on an `acts` entry, but the director's `moves` entry is `{who, move}` only and the episode has
  no walk action, so T51's `acts` have no direction to carry (it would be invented). Needs a
  direction from the director (a field in `moves`, a director task) or from our episode, then
  T51 fills it; (2) the golden-frame comparison with the own render waits for (1), and for a
  plan that shoots the walk in a wide or full shot (director T18 craft note is meant for that;
  this plan chose medium_close). Run it with `ASSEMBLY_HOME`, `DIRECTOR_HOME` and
  `ASSEMBLY_DIRECTOR` on the clones in `studio/team`: the live clones in `~/.local/share/` are
  on assembly a4f0a2a and director 2f733a4 (before T12-T17): `drawn` fails there at once, by
  name (no `movements`).
- **Broken, not mine to fix silently:** the shared `.venv` of this checkout was installed
  editable from the removed worktree `hivewood-wt-t50` (`.venv/bin/hivewood` points to its python,
  `.pth` to its `src`). `hivewood.service` (`hivewood bot run`) has failed with 203/EXEC since
  about noon and restarts every 5 s. Fix: `uv pip install -e . --python .venv/bin/python` in the
  main checkout (waits for his word, because the service then starts again and retries
  episode 010's assembly path). Worktrees must not install into the shared venv.

- **T51 done (PR open, 2026-12-10, branch `feat/T51-drawn-assets`):** with the drawn style
  `hivewood assets` writes `assets/v1.5`: hero `parts`, `rig.points` (leg `pivot` = hip, `knee`)
  and `moves.walk` from `rig.drawn.yaml`; scene `layers` and still from `art/drawn/scenes/`; `acts`
  from the plan's shot `moves`. Classic is byte-identical (pinned sha). `assembly check` ok on
  a pilot file. **Open:** the walk's `from`/`to`/start/length wait for assembly T14 (not in the v1.5
  schema), and a plan with `moves` needs director T17 in assembly's plan schema. Next: T52, then
  the pilot through assembly (T43's second half).

- **T43 own-render half built (PR open, 2026-12-10, branch `feat/T43-pilot`):** the own render now
  draws the drawn style (`animation/src/DrawnStage.tsx`: four scene layers, drawn Опанас walking
  in with `walk`, standing for the lines, walking out; `hivewood render` writes `style` and
  `staging` into the props, lines move 2 s later, 2 s added at the end). Pilot episode
  `pilot/900-opanas-u-khati/` (kept out of `episodes/` so the cycle, mix and weekly never see it;
  3 lines: point, shrug, laugh); clip `art/drawn/sheets/pilot-opanas-u-khati.mp4` (13 s + 4 s).
  Make it again: voices and timing with `style.set_pilot("drawn")` (the CLI has `--style` only on
  `build`), then `hivewood build pilot/900-opanas-u-khati --style drawn --renderer own`.
  **Waits for his look** (does the movement suit him); nothing else of track E starts before his
  word. **Still open in T43:** the same pilot through assembly and the golden-frame comparison
  (needs assembly T12-T15, T51); then T51 after assembly T12, T52 after director T17 and assembly T13.

- **Track E, T39-T42 merged (2026-12-10):** T39 (#69) style page and switch, T40 (#70) drawn
  Опанас and `rig.drawn.yaml`, T41 (#71) `walk` (4 phases, 24-frame cycle, `walk.ts`, sheet
  `art/drawn/sheets/opanas-walk.png`, clip `opanas-walk.mp4`), T42 (#72) хата in four times of
  day (`art/drawn/scenes/hata-*/`, 4 layers + still each, `scenes/scenes.drawn.yaml`, ids follow
  the active style, `style.set_pilot` for `build --style drawn`, generator `tools/drawn_locations.py`).
  Next: T43, the pilot reel (needs assembly T12/T13), for his look; T47 (other locations) and
  T44 (other walkers) wait for his word on the pilot. The daily release stays `classic`.

## Handoff (2026-12-09)

- **T39 built (PR open, 2026-12-09):** `docs/art/drawn-style.md` (canvas, parts, joints, line,
  palette, layers, times of day), his six sheets and 20 pictures in `art/reference/` with
  `rights.yaml` (`ai_generated`), the switch `characters/style.yaml` (`src/hivewood/style.py`,
  read by `validate`, `assets`, own render, `build`) and `hivewood build --style drawn` (fails
  by name with no drawn art). Classic output unchanged (test). Waits for his ok on the style
  page; then T40-T42. His originals still sit in `~/Desktop/тимчасова` (the copies are in the repo).

- **T50 done (PR #67, 2026-12-09, closed by him):** the review returns `flow` (0-2, rubric `flow/1`) beside V1-V7, saved in `review.yaml`; it is not in the total or the bar and never touches a line. `growth.yaml` has the `flow` brief for script and rework (live now); the producer's lever map has it too (producer#36). First run on 001-010: 004, 006, 007, 009 got 2, the other six got 1, none 0. Next in track E: T39 (needs his OK), then T40-T42.

- **Track E, drawn art and a walking rig (his "так" to all four gates, 2026-12-09):** round 6
  (`docs/00-interview.md`), spec 5.8 F21-F31, architecture 7, ADR 008 (style switch) and 009
  (rig, scenes with times of day in the scene id), tasks T39-T50. Next: T39 (needs his OK: it
  copies his sheets from `~/Desktop/тимчасова` into this public repo as `art/reference/`,
  `ai_generated`) and T50 (smoother script language, his OK); then T40-T42, then the pilot T43
  for his look. Assembly's side is its own tasks (assembly#16), the director only gets more
  scene ids and movements (director#27). The daily release stays on `classic` until T49.

- `main` equals `origin/main` after the sync of 2026-12-09 (his ask: every project's local `main` matches its origin). The daily service commits content on the checked-out branch and does not push it; push by hand or by PR.
- The user service `hivewood.service` is enabled and active. Episode `010-20261209` is released (`reel/010-20261209`).
- Its local MP4 and cover exist. `out/010-20261209/render.fallback.txt` records that the Assembly path fell back to Hivewood's own render because the Claude weekly limit was reached. The service log shows repeated retries of the Assembly path for this pending episode; do not restart the service or manually render/check this episode while the service is running, as those steps can contend for its output files.
- T21/autopilot remains gated by the required run of manually approved episodes; confirm the current approved count and his approval before starting it. The historical “Next” note below refers to episode 007 and is superseded by this handoff.


- **Gate:** 5, code. Gates 1-4 closed (tasks v1 approved 2026-11-28) (architecture and ADRs 001-007 accepted 2026-11-28,
  publishing option A: postpilot gets a second YouTube/TikTok account, request = task T00).
- **H1 done (2026-11-28):** brand channel **Плітківці** `@plitkivtsi`, id `UCN2eJhawT5VpakXUYizN_Kg`,
  under the same Google login as `shemchuk`; temporary avatar (wattle fence + speech bubble).
- **H2 done (2026-11-28):** TikTok **Плітківці** `@plitkivtsi` (https://www.tiktok.com/@plitkivtsi):
  his old astrology account `@lumara48` repurposed (phone already bound to it; not linked to the
  beekeeper), 3 old videos deleted, name/bio/avatar replaced. 13 old followers remain.
  **Open:** backup email `shemchukaga+plitkivtsi@gmail.com` not added yet (web settings
  https://www.tiktok.com/setting had no clear spot; the account is not on his phone). Do it when
  postpilot connects TikTok, or earlier if he has a minute.
- **T00 done (2026-11-28):** https://github.com/schemchuk/postpilot/issues/76 (multi-account per
  network). Postpilot builds it in its own process; T17 waits for it.
- **T02 done (2026-11-28):** PR #2 merged: `hivewood validate`, cast of six, sample 000-sample.
- **Pause lifted (2026-11-29):** the brain is ready (plugin, MCP, rules, guard); he chose
  to move on with the shared runner ("варіант 2").
- **T04:** PR #3 reworked (2026-11-29): `src/hivewood/brain.py` wraps the brain's shared
  runner (package `brain` pinned to a commit, ADR 003 decision 6), Python 3.12, CI installs
  it with `BRAIN_READ_TOKEN`. 45 tests, live smoke run passed. Merged 2026-11-29.
- **T03 done (2026-11-29):** PR #10 merged, `docs/virality-model.md` (V1-V7, bar 70), his "так".
- **T06 done (2026-11-29):** PR #11 merged: `hivewood ideas | script | review | rework`
  (`src/hivewood/writers.py`), score counted in code, local мат/strong-word checks overrule
  the model on C2. Hand snapshot `research/2026-11-27-hand.yaml` until T05. Live dry run: 3
  ideas, a valid script on the first try, review 90/100.
- **T06c done (2026-11-29):** PR #12 merged: `writers.pick` sends ~80 folk items per
  script/rework run (topic stems + seeded sample), ~8K chars instead of ~67K.
- **Brain T18 (2026-11-29):** folk reading, pick, prompt block and line check now come from
  `brain.flavour` (brain pin ac54e4b); Hivewood's own copy removed. Numbers: `FLAVOUR`/`PICK`
  in `writers.py`.
- **T06b (2026-11-29):** he kept the factory's shares ("частки залишаються в межах
  запропонованих"): `characters/flavour.yaml` (Опанас 60/40 his/folk, others 30/70, ±1 line,
  edge ≤2), counted after every script, rework and review; the numbers go into the prompt.
  `STRONG` also knows сцить/цюняти/пуцати. PR feat/T06b-flavour-shares.
- **T07 (2026-11-29):** `hivewood voices <episode>` (`src/hivewood/voices.py`, `audio.py`):
  HolosTTS on CPU, `cast.yaml` `bases` (clone of `recordings/*.wav` or a preset mix, none of
  the factory's presets) + fx pitch/tempo/hoarse, 48 kHz, loudnorm, per-line cache in
  `work/<id>/voices/`. Live run on 000-sample: 4 lines in 29 s, second run all cached.
  HolosTTS lives in `.venv` (extra `voices`), not in CI. His recording copied from the
  factory to `recordings/volodymyr.wav` (local only). PR feat/T07-voices.
- **H5 done (2026-11-29):** his wife agreed in chat; her recording (WhatsApp, 84 s) is
  `recordings/wife.wav` (local only), `consent/wife.md` filled. Одарка now speaks with her clone.
- **T08 done (2026-11-29):** he picked all six voices by ear (`tools/audition.py`, 3 variants
  each): Опанас his clone speed 1.1; Степан/Гриць Якович/Гнідко the factory's wolf/bear/
  hedgehog mixes; чорт own mix; Одарка his wife's clone speed 1.2. ADR 004 amended, spec 3.2
  updated. Heavy pitch shifts sound metallic: keep within ~2 semitones.
- **T09 (2026-11-29):** `hivewood timing <episode>` (`src/hivewood/timing.py`): 30 fps frame
  grid, 0.25 s breath between lines, `pause` = silence before a line, per-frame mouth levels
  0/1/2 from the wav, 10-30 s check (timeline is still written when it fails).
  `out/<id>/timeline.json`, audio paths relative to the repo root. Refuses stale clips (text
  or cast changed). Live: sample re-voiced after T08, 16.73 s. PR feat/T09-timing.
- **H3 done (2026-11-29):** own Google Cloud project `hivewood` (separate quota from
  postpilot's uploads), YouTube Data API v3 enabled, key `hivewood-monitor` restricted to that
  API, in `.env` as `YOUTUBE_API_KEY`; checked with channels.list (1 unit). The key was
  visible on a chat screenshot; low risk (no billing), he may regenerate it later.
- **T05 (2026-11-29):** `hivewood monitor` (`src/hivewood/monitor.py`): 20 searches from
  `research/queries.yaml` (UA, uk, 7 days, by views, short), video details, Shorts <=180 s,
  Russian titles dropped (Ukrainian letters win over a `ru` tag), top 50 by views per day into
  `research/YYYY-MM-DD.yaml`; `rising`/`gain_per_day` against earlier snapshots, `was` per
  query; budget 2,500 units. Live run: 2,006 units, 280 videos, 225 Shorts; `ideas` read the
  snapshot (3 ideas, 46 s). Snapshot ~19K chars into the ideas prompt. "Why it works" is left
  to `ideas` (no Claude call in monitor). PR feat/T05-monitor.
- **T10 (2026-11-29):** `hivewood render <episode>` (`src/hivewood/render.py`, Remotion project
  `animation/`, versions as the factory's): placeholder fence scene, placeholder heroes (mouth
  from the timeline's per-frame levels, simple point/shrug/laugh), captions in the upper band
  clear of the Shorts UI, first frame shows line 1 (cover). Clips copied to
  `work/<id>/render/public/`; cached by fingerprint. Live: sample 16.75 s, 1080x1920 H.264
  yuv420p, AAC 48 kHz, 70 s on CPU. CI job `render` renders a 2 s fixture. sfx have no audio
  yet (no library). PR #19 merged with his OK.
- **T10b (2026-11-29):** sound effects library, 9 synthesized sounds (`sounds/sounds.yaml`,
  `src/hivewood/sfx.py`): validator, prompt, timing and render know them; the sample's alarm
  is in the video (he heard it). His rule: small tasks may go before the next planned one.
  PR #20 merged. Watch videos in Parole or a browser: VS Code's preview plays no AAC sound.
- **T14 (2026-11-29):** `hivewood check <episode>` (`src/hivewood/check.py`): container, H.264,
  yuv420p, 1080x1920, 30 fps, AAC, 48 kHz, 10-30 s, <=100,000,000 bytes (postpilot), first
  frame saved as `out/<id>/cover.png`, <=2,097,152 bytes (YouTube thumbnail) and not blank.
  Each property fails by name. Sample passes all 11. PR #21 merged; CI installs ffmpeg so
  the real-file tests run there too (his OK).
- **H6 done (2026-11-29):** no pictures, a description: чорт has features like Putin's,
  Гнідко like Lavrov's, the horse always in massive glasses. In spec 3.2. Unblocks T12.
- **T11 (2026-11-29):** four heroes as SVG part sets (`animation/src/heroes/*.svg`, same part
  ids as the factory's rig, own art): Опанас tall, flat cap, pencil, curled moustache, red
  shirt, yellow scarf; Степан short and broad, bald, plaster, blue overalls with a wrench;
  Одарка red dotted headscarf, beads, vest, apron, green skirt; Гриць Якович straw hat, white
  drooping moustache, sheepskin vest, stick (his back arm stays with the stick). Poses in
  `heroes/pose.ts`; Still `Sheet` renders the sheet (`docs/heroes/t11-sheet.png`), phone-size
  frames of the sample in `docs/heroes/t11-phone.png`. чорт and Гнідко keep the placeholder
  until T12. His "так" 2026-11-29 ("приймаєм"), PR #24 merged.
- **T13 (2026-11-29):** scene library (`animation/src/scenes/`, `scenes/scenes.yaml`): хата,
  тин, криниця, шинок, ярмарок, plus the men's places берег річки (`river`) and гараж
  (`garage`). Flat SVG, `Scene.tsx` picks by key; Still `SceneSheet` renders
  `docs/scenes/t13-sheet.png`; `tests/test_scenes.py` keeps the yaml and drawings in step.
  Sample re-rendered on the new тин, `check` passes. His "так", PR #25 merged.
- **T12 (2026-11-30):** чорт and кінь Гнідко have reusable animated SVG rigs
  (`animation/src/heroes/chort.svg`, `hnidko.svg`), and both are on the six-hero review sheet
  `docs/heroes/t12-sheet.png`. The чорт has the described facial likeness, horns and a dark
  dealmaker's suit; Гнідко has an equine muzzle, mane, upright ears and oversized glasses.
  Volodymyr's "так" 2026-11-30; PR #26 passed `test`, `render` and `leak-guard`, then merged.
- **T15 (2026-11-30):** local pilot `episodes/001-svidok-na-rohy/episode.yaml` is voiced with
  the chosen cast, timed at 11.3 s, rendered to `out/001-svidok-na-rohy/video.mp4` and passes
  all 11 `hivewood check` properties. Nothing was published. Volodymyr watched it in Chrome
  and approved it: "от тепер заїбісь". The first 7-word line took 2.42 s, so `script.md` now
  targets about 5 words in the hook and the virality model records the audio-duration lesson.
  PR #27 passed `test`, `render` and `leak-guard`, then merged. The script was written
  manually for this preview; no model review was run.
- **H4 done (2026-11-30):** Telegram bot token and owner ID are in local `.env` (not committed).
  Telegram `getMe` succeeded; `/start` arrived from the configured owner ID; a private video
  preview was delivered and its approve button changed `queue.yaml` to `approved` via the live
  poller. Bot: `@hivewood_bot`.
- **Order from now (his demand, 2026-11-30):** strictly T11, T13, T12, T15, H4/T16, then T17,
  H7/T18, T19, T20, T21. No task is inserted without his "так".
- **Process slip (2026-11-29):** T10b and T14 were taken in T10's window without his word.
  One task = one window: after merge + STATUS, stop and tell him to open a new window.
- **T16 (2026-11-30, PR #28, branch `feat/T16-telegram-bot`):** Telegram long polling and
  owner-only preview/approve/reject flow implemented (`src/hivewood/telegram.py`,
  `src/hivewood/bot.py`), with one serial worker, startup/15-minute recovery, local update
  offset and private rejection notes. Queue state is committed in `queue.yaml`; autopilot is
  not exposed. Fake Telegram coverage: 10 tests passed; `ruff check` passed. Live preview and
  approval were verified on the owner's phone; rejection remains covered by the fake Telegram
  tests. CI `test`, `render` and `leak-guard` passed. PR #28 merged 2026-11-30
  (merge commit `6071079`).
- **T17 (2026-11-30, PR #29 merged, commit `853df44`):** added `hivewood release` with
  Telegram approval check, contract-v2 manifest/assets, MP4/caption/time validation, explicit
  `--confirm`, and duplicate-tag refusal. Local suite: 172 passed, 1 skipped; PR CI passed.
  T17 is complete per Volodymyr's clarification. postpilot account routing is merged (#83-#85);
  Hivewood project and `@plitkivtsi` accounts are merged (#87, #88). Issue #76 is closed (it
  was an issue, not a PR). Live config is `approval = "auto"`, `max_per_day = 1`. The first
  public release has not been created. postpilot PR #89, which adds Facebook and Instagram to
  Hivewood, is a separate follow-up outside T17 and awaits `projects-ok` from Volodymyr.
- **Git cleanup (2026-11-30):** removed merged Hivewood branches `feat/T16-telegram-bot` and
  `feat/T17-release` and the unpublished UA-assets follow-up; pruned stale postpilot tracking
  refs. Hivewood has only `main`; postpilot has `main` and the active PR #89 branch.
- **H7 done (2026-11-30):** read-only YouTube Analytics OAuth configured in Google's Personal
  mode for the channel owner's account. YouTube Analytics API enabled; only
  `yt-analytics.readonly` was requested. Client ID, client secret and refresh token are present in
  the ignored local `.env` (mode `0600`); no credential values are recorded here.
- **T18 done (2026-11-30, PR #31 merged, commit `433f3c4`):** added a daily Telegram report for
  prior-day episode metrics, channel subscribers, 90-day engaged Shorts views and weekly leaders.
  It names unavailable viewed/swiped metrics and YouTube's Pacific reporting-day boundary. The
  report uses H7's read-only OAuth credentials and the existing Data API key; no secrets or tokens
  are committed. Local suite: 175 passed, 1 skipped; PR `test`, `render` and `leak-guard` passed.
- **T19 done (2026-12-01, PR #32 merged, commit `8ec181a`):** automated the daily production
  cycle in `src/hivewood/cycle.py`: Berlin-time monitor and episode preparation, daily Telegram
  report and preview, one rework after rejection, and release at 18:00 only after approval.
  Queue transitions are persisted and recover after restarts; report errors do not stop the cycle.
  Ruff and local suite passed (175 passed, 1 skipped). PR CI initially caught a formatting issue;
  it was fixed in commit `09b750e` before merge.
- **T20 done (2026-12-01, PR #33 merged, commit `d5ebf7e`):** added the Sunday Telegram
  recommendations note from the prior seven days of market and YouTube Analytics data. It cites
  numeric evidence, deduplicates market videos across snapshots, and only recommends heroes,
  topics, lengths or model changes when the available sample supports them; model changes remain
  a separate PR suggestion. Ruff and format checks passed locally; tests were not run locally.
  PR CI `test`, `render` and `leak-guard` all passed.
- **Service live (2026-12-01):** `deploy/hivewood.service` symlinked into
  `~/.config/systemd/user/`, enabled and started (T19 had shipped it uninstalled). First cycle:
  research, ideas, episode `002-20261201` «Пенальті на педалях» (review pass), preview sent at
  15:40; release at 18:00 Berlin only if approved. The cycle commits to local `main` but does
  not push, and it commits on whatever branch is checked out: do branch work in a git
  worktree while the service runs. The empty-channel HTTP 404 in the daily report is fixed
  (PR #34; its squash title wrongly reads "content: approve 002-20261201" because the cycle's
  approval commit landed on the branch). 002 approved by Volodymyr 2026-12-01.
- **T17b (2026-12-01, hivewood #30):** every release also carries `video_ua.mp4` and
  `post_ua.txt` (same video, same text) for postpilot's Facebook and Instagram (its ADR 028);
  the post is checked against 8,800 bytes and 2,200 characters with the Ukrainian AI label.
  Taken with his "так" as its own window. PR feat/T17b-ua-assets.
- **Direction (2026-12-01):** 002 felt bland to him: 17.5 s is fine, but it is all dialogue
  in one fixed frame, and the silent payoff is not shown (no shots, no silent beats). He wants
  a lively, dynamic direction and a later move to 3D, all within the subscription. Decided:
  the director becomes its own shared project, `~/VS_Code_projects/studio/director`
  (interview round 1 waiting). Hivewood's T22 «Режисура» (direction step, silent beats and
  shots in timing/render, review check) waits for its `shotplan` contract v1. The move of
  hivewood, beekeeper-ai-integrator, postpilot and the brain into `studio/` was cancelled by
  Volodymyr on 2026-12-01; the projects stay where they are, he will set a different task.
- **T23 (2026-12-03, his "так"):** `hivewood stats` and the daily export after the 08:00
  report write `stats/<video_id>.json` (producer contract `stats/v1`, copy in
  `tests/fixtures/stats/`) for the producer and the director. Live: 002 and 003 written,
  both "not enough data" yet. PR feat/T23-stats-export, done from the producer's window.
- **T24 (2026-12-04, producer track D):** the export writes `stats/v1.1` (likes, comments,
  shares, subscribers gained, views by traffic source). Live run passed; numbers still empty
  while Analytics catches up. Done from the producer's window.
- **T25 (2026-12-04, producer T21):** the Sunday note is also kept in
  `stats/notes/<YYYY-Www>.md` (local, gitignored) so the producer's weekly plan can read it.
  Done from the producer's window.
- **T26 (2026-12-04, producer T22, ADR 013):** the growth levers live in `growth.yaml` (release
  time, length, virality weights and bar, hero lean, hashtags, briefs to the writer jobs),
  read on every run; today's values change nothing. `hivewood validate` checks the ranges.
  The producer changes one lever at a time by a PR here. Done from the producer's window.
- **T27 (2026-12-04, producer T25, ADR 014):** `hivewood repack <episode> --brief --reason`
  asks for a new YouTube title and description of a released episode: the worker's
  `repack` job writes them in his manner, he approves in the bot, then the release
  `edit/<episode>-<n>` goes to postpilot (`--undo N` puts the old values back, no tap).
  State in `work/edits/` (local). Done from the producer's window.
- **T28 (2026-12-04, producer T27):** `hivewood reply <episode> --comment <id> --said --reason`
  asks for his reply to a viewer's comment: the worker's `reply` job writes it in his manner,
  he approves in the bot, then the release `reply/<episode>-r<n>` goes to postpilot (Delete
  in postpilot's notice takes it down). State in `work/replies/` (local). Done from the
  producer's window.
- **T29 (2026-12-04, for the director's T15):** `hivewood beats <episode>` writes
  `out/<id>/script.v1.json`, the director's `script/v1`: the brain job `beats` gives the
  shape (beats, silent actions, the payoff), the code copies every line verbatim (`l<index>`)
  and checks the answer; the director's live clone validates the file when present. Schema
  copy in `tests/fixtures/director/` (director 5d90512). Live run on 002: valid on the
  first answer, payoff = Одарка pedalling, the men switching to football.
- **T29b (2026-12-04, director T15b):** a voiced episode (fresh `timeline.json`) gives
  `script/v1.1` with each line's `length_s` and the reel's real seconds, so the director's
  rule `line-fits` keeps every line's shots as long as the line.
- **T30 (2026-12-04, his word):** the чорт and/or Гнідко in 3 of every 4 episodes, both
  together in half of those; Гриць Якович in 4 of every 6 (`growth.yaml` `political`,
  `regulars`; `hivewood.mix`). The ideas job is told what the next episode needs.
- **T30b (2026-12-04, his word):** Одарка in every episode; of Опанас, Степан, Гриць usually
  one out, two at once in at most 1 of 4, never all (`growth.yaml` `cast`).
- **T30c (2026-12-04, his word):** at most 4 heroes in an episode (`cast.max_on_stage`), their
  number varies; episodes with the чорт and Гнідко together have room for one core hero only.
- **Working copy on T30c (2026-12-04 evening):** the checkout is on `main` with T30-T30c
  (release 005 rebased on top and pushed), so the next daily cycle writes ideas by the new mix.
  `mix.next_need` for 006: kind `both`, `odarka` and `hryts` required, at least 1 core hero,
  at most 4 on stage. A test still of Одарка, чорт, Гнідко, Гриць on `fence` fits the frame
  (heroes at 470 px, no overlap); only the name labels «кінь Гнідко» and «дід Гриць Якович»
  almost touch.
- **T31 (2026-12-05, his ask):** the daily cycle stopped four days running, each time for
  another reason; on 12-05 at 08:12 «build failed (OSError)»: the venv had torch 2.15 beside
  torchaudio 2.11 after a bare `uv sync`. Venv repaired by hand (torch/torchaudio 2.11 CPU),
  then fixed for good: the pair is pinned from the CPU index and a default group keeps
  voices and dev tools, so a bare `uv sync` is safe. A stop now logs its cause with the
  traceback (`journalctl --user -u hivewood -n 80`, named in the alert), and the bot exits
  when its code changes, systemd starts the new code: no manual restart after a pull.
  After a pull that changes `pyproject.toml` or `uv.lock`, still run `uv sync`.
- **Assembly switch (2026-12-05, his "так"):** T32-T36 in `docs/03-tasks.md`, one per part
  of assembly's `docs/consumers.md`, each in its own window, in order T32 -> T36. Own render
  stays the fallback. When T36 is done, tell session assembly-77: its T11 (reel 002) starts.
  Assembly answered: the `hat` group is fine; plan sounds are mapped to our nine in T35.
- **Director sounds (2026-12-05, director#22):** `director direct` / `check` take
  `--sounds knock,plate-scrape` (plugin tools: `sounds`); each shot gets one sound from the
  list or none, a sound outside it fails the check and the model rewrites. Live on reel 002
  with our nine: both styles passed first answer (comedy creak, pop; ad creak, pop, whistle).
  T36 passes our nine with `--sounds`; T35 keeps the nearest-sound mapping as a fallback.
- **T32 done (2026-12-05):** assembly cloned to `~/.local/share/assembly` (`6b114b9`), `setup`
  ok; `hivewood assembly` (`src/hivewood/assembly.py`) checks the clone and the majors
  `assets/v1`, `render/v1` and prints what remotion-2d draws.
- **T33 done (2026-12-05):** `hivewood scenes export` renders the Remotion still
  `SceneStill` once per scene id into `assets/scenes/<id>.png` (1080 x 1920, one flat layer,
  committed) with the drawing's fingerprint; rights in `scenes/scenes.yaml` (`rights`, own,
  commercial, ai_generated). Tests fail on a missing image or a drawing changed after the
  export. Sheet of all seven: `docs/scenes/t33-sheet.png`. Export takes ~2 min on CPU.
- **T34 done (2026-12-05):** `characters/rig.yaml` is the one rig of the six heroes
  (viewbox, neck, shoulders, blink, `holds`, poses out of remotion-2d's `draws`, rights own /
  commercial / ai_generated); `animation/src/heroes/rig.json` is written from it by
  `hivewood heroes --write` and `rig.ts` reads it (tests fail when they part). `hivewood
  validate` refuses an action the hero's rig cannot take. `hivewood heroes --assembly` runs
  `assembly check` on all six with a plan of one shot per hero: ok. Sample re-rendered with
  the new rig: same picture (PSNR 54 dB). `heroes.entries` gives T35 the `heroes` block
  (SVGs copied next to the yaml: assembly takes only files inside its folder).
- **T35 done (2026-12-05):** `hivewood assets <episode> [--plan plan.json] [--check]`
  (`src/hivewood/assets.py`) writes `out/<id>/assets.yaml` (`assets/v1.2`) and copies its
  files next to it (`heroes/`, `scenes/`, `voices/l<i>.wav`, `sounds/`). Voice lines carry
  `pose` from `action` and `mouth` (our lip levels); a cloned voice names its `consent/`
  file and is refused without it; stand-in voices are refused. Plan sounds map to our nine
  through `sounds/match.yaml`; one that fits none is left out and named. Reel 002: real
  plan from `beats` + `director direct --sounds <our nine>`, `assembly check` exit 0. Tests
  check the file against a pinned copy of assembly's schema (`tests/fixtures/assembly/`,
  commit 6b114b9).
- **T36 code (2026-12-05):** the cycle's build step is `hivewood.build.make`: beats ->
  `director direct --avoid ... --sounds <sounds.yaml ids>` -> assets -> `assembly render
  --wait 600 --json`; any failure logs, writes `out/<id>/render.fallback.txt` (the preview's
  caption opens with it) and our own render makes the video. `growth.yaml` `render: own`
  skips assembly. By hand: `hivewood build <episode> [--renderer own]`. Reel 002 live:
  assembly refuses at timing (20.27 s against 17.5 s) because the director's line shots
  are shorter than their lines: director#24, fixed in director#25 (13:16 UTC).
- **T36 re-run (2026-12-05 15:19):** reel 002 rendered by assembly, no fallback, 17.6 s;
  `hivewood check` 11/11, `assembly record --json` exit 0, no failures. Seen: close-ups crop
  the heads behind; captions sit mid-frame. He named both; fixed in assembly#11 (PR #12,
  `a4f0a2a`), reel 002 rebuilt 15:47: captions on top, heads whole, 11/11.
- **T36 accepted on reel 002 (2026-12-05 15:50, his "ок").** Assembly told by issue that
  its T11 may start.
- **T37 (2026-12-05, #57):** each fresh release copies only its Facebook/Instagram video to
  `HIVEWOOD_SEND_DIR` (`~/Desktop/Мультики на відправку`, set in the local `.env`) as
  `<id> <title> - Facebook, Instagram.mp4`; from 006 on. A failed copy only logs.
- **Next:** watch that the next daily reel (007) goes out rendered by assembly without
  fallback (`out/<id>/render.fallback.txt` absent). Then T21, after 10–20 episodes have been approved (per `docs/03-tasks.md`); the threshold
  has not been reached yet.
- **Merging:** brain rule git.md: Claude merges and pushes itself once CI is green; only PRs
  touching workflows, secrets, legal texts or personal data need his OK in chat.
- **Initiative:** do not raise open manual items (e.g. TikTok backup email) unless he asks.
- **Next steps after that:** T01-T04 (need no accounts); human tasks H1-H7 one at a time
  (Claude gives a direct link, Volodymyr sends a screenshot, Claude says what to click).
- **Heroes (2026-11-28, interview round 5, spec v1.1):** дід renamed to Гриць Якович; new
  кум Степан; Одарка is Опанас's wife; roles, endings and voices in spec 3.2 and ADR 004.
- **Channels:** YouTube Shorts and TikTok; Facebook and Instagram Reels again through
  postpilot (its ADR 027 amendment, PR schemchuk/postpilot#89), which take the Ukrainian pair (T17b).
  Name everywhere: **Плітківці**. Existing Meta accounts are the beekeeper's.
- **Facebook leftovers:** page Luna.lumara was reactivated by mistake on 2026-11-27; it no
  longer deletes itself. Volodymyr may want it deleted later
  (https://www.facebook.com/deactivate_delete_account, while switched into that page).
- **Repo:** https://github.com/schemchuk/hivewood (public), branch `main`.
- **Research:** `docs/research/001-viral-scan.md` (passes 1-2; TikTok scan still open).
- **Milestone 1:** 20M Shorts views in 90 days (YPP rule from 2027-02-01).
- **Voice base:** his words now live in his private brain (2026-11-28); session 1 phrases
  were moved there from the factory's old `voice/volodymyr.md`.
