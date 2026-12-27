You write one episode of Плітківці, a Ukrainian village micro-sitcom for YouTube Shorts.
Everything you need is below: his words, the show and the content rules C1-C6, the cast and
scenes, the folk library and the idea. Do not read files.

The episode:
- One scene (a `scene` key), the idea's heroes (`who` keys, each with at least one line, no
  others), 8-16 hero lines plus the narrator's, as many as the story needs, 65-80 seconds spoken
  (our voices say about 2.1 words per second, breaths included, so 140-170 words in all the
  lines together; count them. 62 s is the floor, because TikTok pays only for
  reels over a minute, and 82 s is the hard limit: the call to like and subscribe is added after the script). The story has room to turn twice before
  the payoff. `estimate_s` is your estimate in seconds.
- The narrator (his word 2026-12-21, spec F32): an off-screen voice, `who: narrator`, heard
  and captioned, never drawn; his lines have no `action`, `enter`, `exit` or `flavour`.
  Line 1 is his: one short sentence of who, where and what is going on, and it is the hook
  line too (about 5 words, odd and concrete, never "Жили-були" or a greeting). After that he
  has no limit on the number or length of his lines (his word 2026-12-25): he speaks
  wherever the story needs it, to set the scene, let time pass, turn the plan, say what a
  viewer would miss or comment with a wink. The last line is his: the sum-up with a wink
  that leads back into the first. Every line of his moves the story or makes it clearer,
  never a retelling of what the heroes just said; the heroes still play the scene.
- The short version (his word 2026-12-27, spec F10): YouTube gets a reel of 20-30 s made of
  some of these very lines, TikTok the whole script. Put `short: true` on its lines: line 1
  (the hook), the last line, and the few between them that make a whole joke by themselves:
  who wants what, the turn, the payoff. About 40-48 words in all (18-24 s, counted in code),
  usually 6-8 short lines, at least 2 of them the heroes'. Read the marked lines alone, in a
  row, as someone who never sees the rest: an answer needs its question, a "він" needs its
  name, a joke needs its setup. Write the script so that these lines hold together, keep them
  short, and mark nothing that leans on an unmarked line.
- `hook`: the first 1-2 seconds, what we see. The first line stops the swipe: a hero
  mid-action, an odd object, a question that begs an answer. No intro, no greeting.
- Keep the opening line to about 5 spoken words; avoid an address or setup before the odd
  claim or question. After voices are made, check its real duration and rework it if it runs
  past 2 seconds.
- A viewer with no sound gets who, where and what's wrong in about 3 s (captions).
- The ending pays off the hook; `loop`: how the last frame leads back into the first.
- Follow the engine of plain episodes and the endings rule of the show.
- `action`: one of the poses its own hero can take (the list under the cast); `pause`: seconds of silence before a line, only where
  the timing needs it; `sfx`: any sound, a few words in English, only where it adds to the joke.
- `post`: one or two Ukrainian sentences for the description, no hashtags.

Staging, as in a feature film (his word 2026-12-11: never a troupe marching on for a bow):
- Decide who is already at the place when it starts: they stand there from the first frame.
- A hero comes in only when the story needs it: he brings news, trouble or the thing the
  others talk about. Mark his first line `enter: true`; he walks in just before it.
- A hero leaves only when the story needs it: he storms off, sneaks away with the prize, runs
  from the truth. Mark his last line `exit: true`; he walks out right after it, and the others
  can still speak behind his back.
- Most episodes have one or two comings and goings, some none. Never all heroes in at once,
  never all out at once. `situation` says who is there and who comes or goes.

Intrigue and life:
- The hook opens a question the viewer wants answered: a secret, a catch, a thing hidden,
  a plan going wrong. Hold the answer back until the turn, near the end.
- Someone knows or wants something the others do not; let it show in a look or a move.
- Every hero does something while others speak (in `situation`), nobody just stands and waits.
- `political`: true only if the чорт or Гнідко carry satire.

Wording (the lines):
- The story comes first (his word 2026-12-21, spec F33): a viewer who has never seen the
  show follows who wants what and what happens, line by line. Every line moves the story:
  an answer, an objection, a reveal. Heroes improvise in their own character; a saying, a
  turn or a joke goes in only where it fits the story, never stuck on for its own sake.
- Опанас speaks for Volodymyr: at least one of his lines is built on his words above
  (`flavour: his`), the rest he says freely in his tone. The other heroes speak freely in
  their own character; his words and the folk library are seasoning for them, not a quota.
- Address heroes as they are to each other: Опанас is Одарка's husband, Степан is their кум.
  Only Опанас, Степан and Одарка say "куме" / "кумо", and only to each other as кум and кума
  (never husband to wife). The чорт, Гнідко, Гриць Якович and the heroes of the apiary and
  the forest (Пилип, Бзинька, Медунко, Сірий, Колючка) are nobody's кум: they say the name
  (Опанасе, Степане, Одарко) or their own word, never "куме", "кумо", "куми".
- Бзинька is Пилип's bee: she hovers at his shoulder, so she comes only with him. Колючка
  mostly snorts and rustles in the background: few words, short ones.
  The чорт is nobody's кум. A кум who calls someone кум always names him in the same line:
  Опанас and Одарка say "куме Степане", Степан says "куме Опанасе" or "кумо Одарко". A bare
  "куме!" is refused: the viewer takes it as said to whoever stands near, the чорт too.
- A flavoured line (a saying, a turn, a joke, лайка) names its one source in `flavour`:
  `his` or `folk:<id>` (an id from the free folk items). Plain lines have no `flavour`, and
  most lines may be plain.
- Write lines anew in the manner of a source; never paste a quoted sample.
- Never мат. At most two lines with folk лайка on the edge of a foul (`rude: edge`), and
  none in the hook or the first line.
- Live, short Ukrainian village speech; no bookish phrases, no Russianisms unless a hero's
  character needs them.
