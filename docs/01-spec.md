# 01 — Spec

What Hivewood makes and why: requirements, rules, non-goals, success checks. No technology here
(that is gate 3).

Status: **approved v1 (2026-11-27); v1.1 (2026-11-28): heroes from interview round 5.**
Sources: `docs/00-interview.md` (rounds 0-4 closed 2026-11-27, round 5 closed 2026-11-28),
`docs/research/001-viral-scan.md`.

## 1. Vision and goals

Hivewood is a small cartoon studio that runs on its own. Every day it makes a short, simple
animated Ukrainian-language sitcom episode about the village of Плітківці and publishes it to
YouTube Shorts, with TikTok second. Topics and formats follow data on what Ukrainian viewers
actually watch; the wording comes from Volodymyr's own way of talking; two heroes speak with his
cloned voice and his wife's. Volodymyr leads ("командує парадом") and spends about one hour a day.

Goals, in order:
1. **Milestone 1: YouTube monetization.** 20M qualified Shorts views in 90 days (the rule for
   new YPP applicants from 2027-02-01).
2. **Milestone 2: income.** At least 1000 EUR per month by about 2027-05-27, from a mix: Shorts
   revenue after YPP, brand integrations, viewers abroad, long-form compilations, TikTok.
3. **No negatives.** No strikes, no limited-ads channel, nothing that makes Volodymyr blush in
   front of viewers.

## 2. People and roles

| Role | Who | Does |
|---|---|---|
| Showrunner | Volodymyr | approves or rejects episodes, switches autopilot on and off, reads the daily report, gives reference pictures and his corrections to wording; about 1 hour a day |
| Voice | Volodymyr's wife | lends her voice for female roles (Одарка, others later); her consent recorded 2026-11-27 |
| Studio | Claude, within the cheapest Claude subscription | monitoring, ideas, scripts, production, publishing hand-off, reports |
| Viewer | the public | watches, comments, shares |

The studio stores no personal data of viewers beyond what the platforms' own statistics show.

## 3. The show

### 3.1 Format

- A **village micro-sitcom**: one scene, one situation, two or three heroes. The laugh grows out
  of who the heroes are (Ostap Vyshnia's warm village humour, Ilf and Petrov's schemer,
  Podervianskyi's deadpan), not from a retold anecdote.
- **Length** 62-90 seconds (his pick 2026-12-25: TikTok pays only for videos over a minute); the first 1-2 seconds must stop the swipe; the ending feeds back into
  the beginning (a loop) wherever the story allows.
- **Look**: simple, almost schematic 2D animation, flat colours, few moving parts. Recognisable
  heroes beat detailed drawing.
- **Language**: Ukrainian; burned-in Ukrainian captions on every line (many watch without sound).
- **Audience**: adults and teenagers. Not "made for kids".
- **Narrator** (his word 2026-12-21, F32; free since 2026-12-25): an off-screen voice opens
  each reel (who, where, what is going on), speaks in the middle as often and as long as the
  story needs, and sums up at the end. The reel must make sense and meet the standards.

### 3.2 Heroes (the circle may grow)

| Hero | Character (first draft, refined at character design) | Voice |
|---|---|---|
| Опанас | Одарка's husband; the inventor in Ostap Bender's line: ideas gush out of him on the edge of fantasy | Volodymyr |
| Степан | the кум of Опанас and Одарка; Опанас's friend "не-розлий вода"; "золоті руки" with no brakes, rushes to turn every idea into life at once | mix of preset voices, lower and hoarse (the factory's wolf; T08, 2026-11-29) |
| Одарка | Опанас's wife; sharp tongue, knows all the village gossip, steps into every plan of the friends | Volodymyr's wife (her own recording) |
| дід Гриць Якович | the arbiter ("третейський суддя"); silent for most of the scene, then a verdict with a touch of humour | mix of preset voices, low and slow (the factory's bear; T08, 2026-11-29) |
| чорт | the folk devil; features like Putin's; comes with "profitable offers"; in the village the tell-tale ("ябеда"), secretly Одарка's ally | own voice (mix of preset voices, not Volodymyr's) |
| кінь Гнідко | a horse with features like Lavrov's, always in massive glasses; speaks rarely, in short same-type phrases; sympathises with the friends, keeps hinting at the link between the чорт and Одарка | mix of preset voices (the factory's hedgehog; T08, 2026-11-29) |

**From the beekeeper factory (his word 2026-12-21, F34).** The factory is frozen and its
heroes come to Плітківці, each with a new voice (their old voices are now Степан's, Гриць
Якович's and Гнідко's):

| Hero | Character | Voice |
|---|---|---|
| Пилип | an odd village beekeeper who spends most of his time talking with nature, yet does not shun company and a strong word (and not only a word); also an automator of processes (his words, in the brain) | new (F35), not Volodymyr's clone |
| Бзинька | his bee, small, hovers at his shoulder, his sharpest critic | new (F35) |
| Медунко | the polite bear from the forest, always after honey, says "Добрий день" | new (F35) |
| Сірий | the old sly wolf, the forest postman | new (F35) |
| Колючка | the unsociable hedgehog of the apiary, mostly in the background with a snort and a rustle | new (F35) |

None of them is anybody's кум. Their looks are the factory's drawn sheets.

**Who is whose (his word 2026-12-15).** Опанас is Одарка's husband. Степан is their кум: Опанас
and Степан call each other "куме", Одарка and Степан "куме" / "кумо". Nobody else is anybody's
кум: the чорт, Гнідко and Гриць Якович never call a hero "куме" or "кумо", they use the name
(Опанасе, Степане, Одарко) or their own word. A кум who calls someone кум names him in the
same line ("куме Степане", "куме Опанасе", "кумо Одарко"), so a bare "куме" is never taken as
said to the чорт (his word 2026-12-18, after 019: "чорт нікому не кум"). Опанас and Степан both carry the show: the code
brought back a core hero who had been out of the frame for two episodes in a row (3.4; lifted 2026-12-23).

**Engine of plain episodes.** Опанас and his кум Степан never scheme against Одарка. They live their men's
pastimes: fishing, hunting, horilka, football and sport (mostly watched, sometimes done in
their own way), curious magazines, tinkering with machines. They are inventors of new and
long-forgotten old ideas and keen on the pranks of all the village men. Одарка steps in
mostly from envy that the men have such worthy and interesting pastimes; this is also her
kinship of spirit with the чорт. Whatever they do in full secrecy, she finds out (the чорт
tells). Гриць Якович settles the dispute.

*Writers' room note, never on screen:* Volodymyr's folk tale explains her: God made man first,
free to create; egged on by the чорт, He envied man's carefree life and made woman to slow his
growth. The tale touches religion (C1), so no episode tells, shows or hints at it.

**Endings.** Usually the friends seem to give in, then their wit and humour get them what they
want, so that the wolf is fed and the sheep are whole. About 1 episode in 4-5, Одарка wins almost cleanly, and
the friends still pull a smaller trick as satisfaction. She never gets full agreement: the
friends live by the folk advice to hear the wife out and do the
opposite.

Looks of the чорт and the horse (H6, 2026-11-29): Volodymyr gave a description instead of
pictures: the чорт has features like Putin's, the horse like Lavrov's, and the horse always
wears massive glasses.
The satire targets the figures and their deeds, never Russians as a people.

### 3.3 World

The village **Плітківці**: hut, fence, well, tavern, fair. Modern life walks in: blackouts,
smartphones, prices, queues, bureaucracy. With the drawn art (5.8) eight places: хата, річка,
колодязь-журавель, тин, корчма, гараж винахідників, кузня, ярмарок (his round 6, 2026-12-09).
From the factory (his word 2026-12-21, F34): Пилипова пасіка, the queen lab, the wintering
cellar, the workshop, the veranda, Пилипова хата, his honey stall at the fair and Медунко's
den in the forest.

### 3.4 Cadence and mix

- 1 episode per day at the start; 2 per day if the format takes off (decided on data).
- **Since 2026-12-23 (his word, producer session): no rule says who appears or when.** His
  words: "зняти правила коли і хто появляється, дати режисеру повну свободу". The ideas and
  script jobs pick the heroes the story needs from the whole cast (the village, the чорт and
  Гнідко, the apiary and the forest, guests of the jar). The earlier rules (political 3 of 4,
  Гриць Якович 4 of 6, Одарка always, the core heroes' mix, a core hero back after two
  episodes away; his words of 2026-12-04 and 2026-12-15) are lifted.
- The stage still fits at most 4 heroes (a limit of the one-frame 2D stage, not a rule of who).
- **Places rotate** (his button 2026-12-23): an episode does not take the place of either of
  the two episodes before it (023-025 were all in the хата). A script may ask for a place that
  is not drawn yet; it is drawn in the show's look and kept for good (F38).

## 4. Core flow

1. **Monitor.** The studio regularly scans Ukrainian Shorts (and later TikTok) for what is
   rising: topics, situations, formats, lengths. It also reads the channel's own statistics.
2. **Ideas.** From the scan, the studio proposes episode ideas that fit the show (section 3).
   A trend is used only as a spin in our world, never copied.
3. **Script.** Each idea becomes a script: scene, heroes, lines, the hook, the loop. Wording
   follows Volodymyr's voice base. Every script passes the checks in section 6 before production.
4. **Produce.** The studio makes the episode: picture, animation, voices, captions, sound.
5. **Approve.** Volodymyr gets the finished episode with two buttons: **approve** (publish this
   one) and **autopilot** (publish without asking from now on). Reject sends it back with his note.
6. **Publish.** Approved episodes go to YouTube Shorts and to TikTok through postpilot. TikTok
   stays a manual finish while postpilot only sends drafts there.
7. **Report.** Every day Volodymyr gets a short report (section 5.6).
8. **Learn.** The statistics feed the next monitoring round: what held viewers is done more,
   what lost them is changed.

## 5. Requirements

IDs are referenced by tasks and tests later.

### 5.1 Monitoring
- **F1** The studio keeps a written **virality model**: a checklist of what makes a Short work
  (hook in 1-2 s, retention, loop, payoff, clear topic, evergreen vs trend), based on
  `docs/research/001-viral-scan.md` and updated as data comes in.
- **F2** A monitoring round finds rising Ukrainian Shorts in comedy and everyday life and
  records, per item: views, age, length, format, topic, why it works (by the model).
- **F3** Monitoring runs on a schedule (frequency decided at gate 3) and its results are kept,
  so later rounds can compare.

### 5.2 Ideas and scripts
- **F4** Each idea states which data point it comes from and which hero(es) carry it.
- **F5** Each script states: hook (first 1-2 s), situation, lines per hero, ending (loop or
  punchline), length estimate, political or not.
- **F6** Scripts use Volodymyr's turns of phrase from the shared voice base; they do not copy
  jokes from other channels word for word.
- **F7** Every script is scored against the virality model (F1) before production; a script
  below the bar is reworked or dropped.

### 5.3 Production
- **F8** Heroes look the same in every episode (one design per hero, reused).
- **F9** Each line is voiced by its hero's assigned voice; captions match the spoken words.
- **F35** (his word 2026-12-25) Every reel ends with a direct call to like and subscribe, said
  and written on screen, by Бзинька.
- **F10** Episodes fit Shorts and TikTok: vertical, 62-90 s (his pick 2026-12-25: TikTok's
  Creator Rewards count only videos over 1 minute; 62 s leaves a margin; 90 s is what
  Facebook's API takes, so one reel fits every network). `hivewood check` refuses a video
  outside it before it is queued. A finished script is never cut to fit (his word 2026-12-25):
  a reel a little too long or too short is voiced 8 % slower to 10 % faster, every word kept.
  Each reel has two versions (his word 2026-12-27, T100, ADR 010): 20-30 s for YouTube, made of
  the script's own lines, and 62-90 s for TikTok, Facebook and Instagram. He sees and approves
  both in one message.
- **F11** Every episode carries the platforms' AI/synthetic-content disclosure where the
  platform requires it.

### 5.4 Approval and autopilot
- **F12** Volodymyr can approve, reject (with a note) or switch autopilot on and off, from his
  phone, with one tap each.
- **F13** On autopilot, episodes still pass every check in section 6; a failed check stops that
  episode and tells Volodymyr.
- **F14** The first 10-20 episodes are approved by hand; autopilot is offered only after that.

### 5.5 Publishing
- **F15** Publishing goes through postpilot, to Hivewood's own YouTube channel and TikTok
  account (not the beekeeper ones).
- **F16** An episode is never published twice; a failed publish can be retried safely.

### 5.6 Reports
- **F17** A daily report for Volodymyr in conclusions, few numbers (his word 2026-12-27): how
  each of the last reels behaves next to the usual, what was different about it, where the
  channel goes, and the weak spot. A cause is named as likely until it is proven.
- **F18** A weekly note proposes changes to the show (heroes, topics, length) based on data;
  it is kept for the producer (`stats/notes/`), not sent to him.
- **F19** Long-form compilations (several episodes, 60+ s for TikTok, several minutes for
  YouTube). *Now, not later (his "так" 2026-12-15, tasks T67-T68):* a week is one story. On
  Monday the week's story is planned; each daily reel is one of its moments and still a whole
  joke of its own. On Sunday a long episode tells the whole story: the week's moments, new
  scenes between them (what happened in between, why the heroes did it) and a finale the
  reels do not have, 4-6 minutes, vertical first. His word: "Головне, щоб збірка вже несла
  якийсь смисл і доносила до глядача цілісну історію з розкриттям характерів героїв." Why
  (the producer, T41 there): a Ukrainian Shorts view is the cheapest there is (about 0.02 USD
  per 1 000); watch hours and the long videos' ads come only from long videos.
- **F20** Brand integrations into episodes, only on Volodymyr's yes per brand.

### 5.8 Drawn art and a walking rig (round 6, his "так" 2026-12-09)

Source: `docs/00-interview.md` round 6. Changes how the show is drawn and moved, not its
voice, words, world or heroes (brain stays law there).

- **F21** The six heroes (Опанас, Степан, Одарка, Гриць Якович, чорт, Гнідко) are redrawn as
  **SVG vector**, in parts with joint points, over his sheets; one design per hero, the same
  in every episode (F8). His sheets and pictures stay in the repo as reference.
- **F22** Two special rigs: **чорт** (tail, trident, horns; the tail moves on its own) and
  **Гнідко** (four legs, mane, tail, muzzle; a horse's walk cycle, not a human one). The four
  others share the human rig with arms and legs in opposite phase and a sway of the body.
- **F23** Eight locations in 9:16, built in layers (for example sky / building / trees and
  fence / road). хата, річка, колодязь-журавель and тин come in four times of day (світанок,
  ранок, золотий вечір, зоряна ніч); корчма, гараж винахідників, кузня and ярмарок have one
  picture each.
- **F24** The time of day of a scene comes from the **script**.
- **F25** Movements: `walk`, `wave`, `sit`, `carry`, `look_around`, `hands_on_hips`,
  `head_shake`. A movement is added later as data plus drawings, without rewriting the
  pipeline; the director and the assembler get the list.
- **F26** A **switch** `characters/style.yaml` (`heroes` and `scenes`, each `classic | drawn`)
  is read on every run. The old art stays as the fallback and nothing is deleted; one line
  returns the release to it. `drawn` is set only when everything is ready for a full release
  in the new format (all six heroes, all eight locations) and he says "так".
- **F27** The daily release never stops during the change. The assembler (main path) and
  Hivewood's own render (fallback) show the **same** walk; tests compare `rig.yaml`,
  `rig.json` and `assets.yaml`, golden frames guard the poses.
- **F28** A **pilot first**: Опанас in the хата (entry, walk, gesture, line, exit) for his
  judgement of the movement style; only then the other heroes, in this order: Степан,
  Одарка, Гриць Якович, чорт, Гнідко, then the remaining locations and movements.
- **F29** Every sheet and picture in the repo carries the rights label `ai_generated` (all
  are his AI-made sketches); the AI disclosure of F11 stays on every episode.
- **F30** The language of scripts is smoother: connected speech, not a set of quotes strung
  together. A separate task (writer's brief and the script check), under the producer's
  rules for Hivewood's script and promotion; brain stays law for his voice.
- **F31** Sound effects and music come through ElevenLabs by the assembler (assembly#15) and
  start only when he puts the API key in; nothing is spent before. Since 2026-12-27 (his word)
  the music is made melodies played in turn, a new one only from credits left at the end of
  the month; the sounds are never saved on.

- **F32** An off-screen **narrator** (his word 2026-12-21): opens with who, where and what is
  going on, and has the last line. Its own voice, heard as nobody in the cast; its lines get
  captions like the heroes'. The length limit of F10 holds. Since 2026-12-25 (his word: the
  reels grew longer, give the narrator more time, no limit on the number or length of his
  lines; what matters is that the video makes sense and meets the standards) he speaks in
  the middle as often and as long as the story needs; only the hook stays short (the first
  line stops the swipe in 1-2 s).
- **F33** **Heroes improvise** (his word 2026-12-21): a line serves a clear, interesting story
  first. His words and the folk library are seasoning, not a quota: Опанас says at least one
  line built on his words per reel, every other hero speaks freely; a saying goes in only
  where it fits the story. Never мат, the edge limit, the кум rules and C1-C6 stay. This
  replaces the 60 % / 30 % shares of `characters/flavour.yaml`.
- **F34** The beekeeper factory's heroes (Пилип, Бзинька, Медунко, Сірий, Колючка) and its
  places join Hivewood (his word 2026-12-21); the rule "the beekeeper cast must not influence
  Hivewood" is lifted. Their character is as written in 3.2, not the factory's IT plot.
- **F35** **New voices** for the narrator and the five factory heroes from free local engines
  with commercial use allowed (HolosTTS mixes of unused presets, `tts_uk`); never a voice
  already in the cast, never his clone. He picks each from an audition of up to three takes
  by buttons in the bot.
- **F36** **Guest heroes** (his question 2026-12-21): a script may bring in a hero the story
  needs; it is built from the drawn parts (a villager rig with new colours and marks, no
  photo face), gets an unused voice mix and goes into a jar of guests for good (his word
  2026-12-21: "героїв-гостей колекціонуй у якійсь банці для того щоб можна було завжди
  перевикористати"); a later script brings one back by its key, same look and voice. At most
  one guest per reel. Each guest has a face of its own (his word 2026-12-21: "зроби зміну облич
  для героїв-гостей"): skin, nose, brows, eyes and a mark, from fixed lists.

- **F37** **Free cast** (his word 2026-12-23: "зняти правила коли і хто появляється, дати
  режисеру повну свободу"): no quota of heroes or kinds of episode; the jobs pick by the story.
  At most 4 on the stage; one guest per reel stays (F36).
- **F38** **Places by need** (his button 2026-12-23): places rotate (not the place of the two
  episodes before); a script may name a new place in words, the build draws it in the drawn
  look, keeps it in `scenes/scenes.drawn.yaml` and `art/drawn/scenes/<id>/` for good, and a
  later script takes it by its id. The engine that draws it is chosen by him from what is
  found ready (free or paid, with its licence) before it is built.

- **F39** **Our own render only with his consent** (his word 2026-12-25): when assembly fails,
  no other video is made or released until he says so, for that episode. He can have assembly
  build the episode again as many times as he wants, after a failure or from any preview,
  until it is released. If he
  taps nothing for a while after a failure, assembly tries again by itself, and after three
  more failed tries he is asked again (his word 2026-12-25).

## 6. Content rules (checked for every script and episode)

- **C1 Taboo**: no jokes about the dead and wounded, prisoners, religion, nationalities as such,
  children.
- **C2 Language**: Ukrainian folk words "on the edge of a foul" are allowed (срака, пісяти,
  цицьки, дупа and the like); no мат; no strong words in the first seconds of an episode.
- **C3 Satire**: mocks the figures and their deeds, not a people; no calls to violence; not the
  focus of every episode (section 3.4).
- **C4 Originality**: our heroes, our world, our wording. No re-dubbed clips of other cartoons,
  no characters from other studios, no word-for-word copies of other channels' jokes.
- **C5 Not repetitive**: episodes differ in situation and story, not just in text on the same
  template.
- **C6 Blush test**: nothing Volodymyr would be ashamed to show to viewers, friends or an
  employer.

## 7. Non-goals

- No beekeeping bias in topics (the factory's heroes joined in F34; only Volodymyr's voice is his own).
- No languages other than Ukrainian for now.
- No paid AI API by default; nothing paid beyond 10 EUR per month on top of the Claude
  subscription without Volodymyr's yes.
- No static joke cards, no AI-photoreal "people", no reused clips.
- No kids' content.
- No live streams, no long-form originals (only compilations, later).

## 8. Constraints

- Budget: cheapest Claude subscription plus at most 10 EUR per month.
- Tokens: economical, at the level of the beekeeper factory.
- Volodymyr's time: about 1 hour per day.
- Secrets only in `.env`; Volodymyr puts them there himself.
- Ask before: creating the GitHub repo, creating channels, publishing, spending money.

## 9. Success checks

- **Day 30 after the first episode** (proposal): at least 25 episodes published; at least one
  episode over 100K views; average "viewed vs swiped away" improving week to week. If no episode
  passes 20K, the format is reviewed with Volodymyr before going on.
- **Day 90**: 20M qualified Shorts views in the last 90 days, or a clear trend toward it. If far
  off, the show changes (heroes, topics, length) based on the weekly notes.
- **About 2027-05-27**: at least 1000 EUR per month from the income mix.

- **Drawn art (F21-F31):** the pilot (Опанас in the хата) approved by him; then all six heroes
  and eight locations done, the switch set to `drawn` on his "так", and the daily release
  unbroken throughout (no day missed because of the art change).

## 10. Open for gate 3 (architecture)

Drawn art (round 6):
- Format of a layered scene and of a rig's parts in SVG; where `style.yaml` is read and how
  the two renderers share it.
- A time of day named for a location that has only one picture: ignored, or a failed check.
- Where the time of day sits in `script/v1` (the director's contract) and how the director
  learns the new movements and locations.
- How the script check (F7) measures smooth language (F30).
- Which sounds the new movements need (steps, hooves, the tail) and their ids.

Earlier:

- How episodes are animated within the subscription and the budget.
- How the two voices are cloned and kept (consent stored); voices for the чорт and the horse.
- How monitoring reads YouTube (and later TikTok) data, how often, and at what cost.
- Postpilot: publishing to a second YouTube channel and TikTok account.
- Where the approve and autopilot buttons live (for example a Telegram bot).
- Where the shared voice base lives long term.
