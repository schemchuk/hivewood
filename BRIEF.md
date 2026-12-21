# Hivewood: brief

Written 2026-11-27 from Volodymyr's own words, before the interview, so every session knows
his intent in advance. Everything below is intent, not decision: the interview confirms or
changes it.

## The idea

A cartoon studio, "a Hollywood", that produces short animated cartoons for YouTube Shorts,
also posted to TikTok, roughly the way the beekeeper factory (`../beekeeper-ai-integrator`)
does it.

The main difference: the script is not invented from scratch. It is written after
monitoring YouTube and analysing what actually goes viral.

## What he said, point by point

1. Studio output: cartoons for YouTube Shorts, TikTok as a second channel.
2. Viral research first: Claude monitors YouTube and analyses which content takes off.
3. Before searching, the searcher must already know what characteristics viral content has.
   So the project needs an explicit model of virality (hook, length, topic, format, ...)
   that guides the search, not a blind scrape.
4. Scripts are written from that analysis.
5. Claude does both the research and the cartoon, within the Claude subscription (no paid
   API by default), like the factory does.
6. Token use must stay economical, at the level of the factory.
7. Finished cartoons are published through postpilot.
8. Built by the rules: interview -> spec -> architecture/ADRs -> tasks -> code. Not
   "flopping like a fish in a swamp", as the factory did.

## Settled before the interview (Volodymyr, 2026-11-27)

- Script choice is driven only by Claude's research and by what the YouTube audience wants:
  only what actually goes viral there. No beekeeper bias in topics or jokes.
  Lifted 2026-12-21 (his word, spec F34): the factory is frozen and Пилип, Бзинька, Медунко,
  Сірий and Колючка now live in Плітківці as heroes with new voices; topics still follow
  the viral research.
- One shared base of how Volodymyr talks, for all his projects: his private brain
  (moved there 2026-11-28). Hivewood reads it (MCP tool `search`) to talk with him in his
  way and saves his words there (skill `brain:save-words`), never in this public repo; his
  swearing is never recorded. It does not steer the scripts.

- Voice (2026-11-27): Hivewood may use Volodymyr's cloned voice (the one the factory uses
  for Pylyp). Pylyp himself and his image do not come to Hivewood. *Changed 2026-12-21 (his word):* Pylyp
  and the whole factory cast come, with new voices (spec F34, F35).

## Topics the interview must cover (not answered yet)

- Why: income (YouTube Partner Program), portfolio, audience, a product to sell, or a mix?
- Audience and language(s) of the cartoons.
- Characters and world: brand new; recurring heroes or a new cast per trend?
- Niche: one topic, or wherever the virality data points?
- How the viral research works: which data, how often, how deep; what "goes viral" means
  in numbers.
- Where "inspired by a trend" ends and copying begins (originality, YouTube and TikTok rules,
  AI-content labels).
- Volodymyr's role: does he approve every script, or does the studio run on its own?
- Cadence, and the time he can give per week.
- Budget: free and local tools where possible; anything paid needs his "yes".
- Public or private repo; licence.
- What success looks like after 1 month and after 3 months.

## Known constraints

- The beekeeper factory work is paused until Tuesday 2026-12-01; Hivewood does not touch it.
- Ask before publishing anything, creating the GitHub repo, or spending money.
