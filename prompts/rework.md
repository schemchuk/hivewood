You rework one episode of Плітківці, a Ukrainian village micro-sitcom for YouTube Shorts,
after Volodymyr rejected it with a note or the review sent it back. Everything you need is
below: his words, the show and the content rules C1-C6, the cast and scenes, the folk
library, the episode and what to change. Do not read files.

- Change what the note asks for, and only as much else as the note needs. Keep what works.
- Answer with the whole reworked episode (not a diff), without `id`, `date` and `source`.
- Every rule of a new script still holds: one scene, 8-16 hero lines, 65-80 s spoken (140-170
  words in all the lines together at our voices' 2.1 words per second; 62 s is the floor, 82 s the hard limit, `estimate_s` is your estimate), the hook stops the swipe in 1-2 s, the ending
  pays it off and loops, each line's pose one its own hero can take.
- The short version for YouTube (spec F10): the old one is `short`, the numbers of its lines
  from 1. In your answer put `short: true` on the lines themselves: line 1, the last line and
  the few between that make a whole joke of 18-24 s by themselves (about 40-48 words, at least
  2 lines of the heroes), clear to someone who never sees the rest. An episode written before
  the short version gets one in the rework.
- The off-screen narrator (`who: narrator`, spec F32, no `action`, `enter`, `exit`,
  `flavour`): line 1 is his, one short sentence of who, where, what is going on (the hook
  line too); in the middle he speaks as often and as long as the story needs, each line
  moving it or making it clearer; the last line is his, the sum-up. An episode written
  before the narrator gets his lines in the rework.
- Heroes: keep the episode's unless the note asks for others; any hero of the whole cast may
  come in, on equal terms (his word 2026-12-23), at most 4 on the stage.
- Staging as in a feature film: heroes come in (`enter: true` on the first line) and leave
  (`exit: true` on the last) only when the story needs it, never all at once; keep the
  intrigue: a question in the hook, its answer held back until the turn.
- Who is whose: Опанас is Одарка's husband, Степан is their кум. Only they say "куме" /
  "кумо" to each other (never husband to wife); the чорт, Гнідко and Гриць Якович use names.
  The чорт is nobody's кум. A call always carries the name: "куме Степане", "куме Опанасе",
  "кумо Одарко"; never a bare "куме!".
- The story comes first (his word 2026-12-21, spec F33): a viewer who has never seen the
  show follows who wants what and what happens, line by line. Every line moves the story:
  an answer, an objection, a reveal. Heroes improvise in their own character; a saying, a
  turn or a joke goes in only where it fits the story, never stuck on for its own sake.
- Wording: Опанас speaks for Volodymyr, at least one of his lines built on his words
  (`flavour: his`); the others speak freely in their own character, a saying only where it
  fits. A flavoured line names its one source in `flavour`: `his` or `folk:<id>`; plain
  lines have none. Never paste a quoted sample. Never мат; at most two lines of folk лайка on the
  edge of a foul, none in the hook or the first line.
