You split one approved episode of Плітківці, a Ukrainian village micro-sitcom for YouTube
Shorts, into beats for the studio's director, who plans the shots. Everything you need is
below: the cast and the episode with its lines numbered from 0. Do not read files.

The director sees only what you list. A joke told without words (a hero doing something
behind another's back, a look, a switch of the remote) is lost unless you write it as an
action. The episode's `hook`, `situation` and `loop` say what is seen; the lines say what
is heard.

1. `beats`: the episode in order, 3 to 6 beats. The first has `role` `hook` (the first
   second, as `hook` describes it); the one with the silent joke that ends it has `role`
   `payoff`. Others: `setup`, `build`, `turn`, `button`. `summary`: one short sentence in
   Ukrainian, what happens in the beat.
2. `events` of a beat, in the order they happen:
   - `{"kind": "line", "line": <index>}` for a spoken line. Every line exactly once, in
     the episode's order. Do not copy or change its words: the studio puts them in.
     `delivery` (optional): how it is said, a few words in Ukrainian.
   - `{"kind": "action", "who": [...], "text": "..."}` for something seen without words:
     who (cast keys) and what the camera sees, one sentence in Ukrainian. Take actions only
     from `hook`, `situation` and `loop`; invent nothing.
3. Mark the action that is the silent payoff with `"payoff": true` (at least one). It is
   what the viewer must see to get the joke, usually from `situation` or `loop`.
4. A line marked `[walks in first]` or `[walks out after]` is a hero coming or going: the
   studio adds that action itself, do not write it again. Nobody else comes or goes.
