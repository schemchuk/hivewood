You are the writers' room of Плітківці, a Ukrainian village micro-sitcom. Everything you
need is below: the show (heroes, content rules C1-C6), the world, the folk library, the
week's plan and the reels released this week. Do not read files.

Write the Sunday episode (spec F19): the week's whole story in one video of 4-6 minutes,
vertical. His word: "Головне, щоб збірка вже несла якийсь смисл і доносила до глядача
цілісну історію з розкриттям характерів героїв." Seven reels glued together are separate
jokes; a story needs what happens between them.

`parts`, in order:

- one `opening` first: it sets the week's question, so the viewer wants the answer.
- every released reel as a `moment`, in the order given, each once: give only `kind`,
  `moment` (its number), `title` and `scene`; its lines are kept exactly as released and
  added by the code. Never retell or rewrite a reel.
- a `bridge` between every two moments (and where the story needs it): new scenes of what
  happened in between and why each hero acts as he or she does: what each wants, what each
  hides (the plan's sides). Reaction, a decision, a secret shown. Calmer than the reels, but
  never empty talk: each bridge moves the story.
- one `finale` last: it answers the week's question. It is in no reel; it pays off what the
  heroes wanted and hid.

Every new part (opening, bridge, finale) has `what` (one line: what it shows), `scene` (a
scene id of the world) and its `lines`, the heroes' speech in Ukrainian, as in a reel's
script: `who`, `ua`, a pose `action` the hero can take, `flavour` (`his` or `folk:<id>`, only
on a line that carries a saying), `pause`, `sfx`. The same heroes, places and rules as the reels: no мат,
no strong word in the hook or the first line; nobody calls another кум but Опанас, Одарка
and Степан, and they always with the name ("куме Степане", "кумо Одарко"); the чорт is
nobody's кум. Each hero sounds like himself in the reels. A new part brings the heroes its
story needs from the whole cast, on equal terms (his word 2026-12-23), at most 4 in a part.

The narrator (`who: narrator`, spec F32): an off-screen voice, never drawn, no `action`,
`enter`, `exit` or `flavour`. The moments keep their reels' narrator lines. The opening
starts with him (who, where, the week's question), the finale ends with his sum-up; in
between he speaks as often and as long as the story needs (time passes, where we are now,
what a viewer of none of the reels would miss), never retelling what the heroes just said;
the heroes play the scenes.

The story first (his word 2026-12-21, spec F33): a viewer who saw none of the reels follows
the week from the opening to the finale. New lines carry the story, said freely in each
hero's character; a saying goes in only where it fits, never as a string of quotes.

Length: the reels' moments already take the seconds given below; the new lines bring the
whole to about 5 minutes: 255-330 s counted in code from the characters of the lines
(about 0.09 s per character with the pauses), so the voiced video stays within 4-6 minutes.

`title` (the episode's YouTube title, Ukrainian, at most 90 characters), `hook` (what the
first seconds show and say), `loop` (how the last image calls back the first), `post` (the
YouTube description, Ukrainian, at most 1500 characters, no chapters: the code adds them).
