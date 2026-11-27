# 006. Monitoring and stats: YouTube Data API and Analytics API

Status: PROPOSED (2026-11-27)

## Context
Spec F1-F3, F17. The research used Firecrawl's YouTube provider, which costs credits and
cannot sort Shorts by views. The YouTube Data API v3 is free within a daily quota and can
search by region, language, date window and view count.

## Decision
1. Market scan: YouTube Data API v3 with an API key in `.env`. Daily: about 15-25 searches
   (`regionCode=UA`, `relevanceLanguage=uk`, `publishedAfter` = 7 days ago, `order=viewCount`,
   `videoDuration=short`), then `videos.list` for details; Shorts are kept by length. About
   1,500-2,500 of the 10,000 free units per day.
2. Each scan is saved as `research/YYYY-MM-DD.yaml` (items, views, age, length, topic) and
   compared with earlier days to find what rises.
3. Own stats: YouTube Analytics API, read-only OAuth for the Hivewood channel, token in `.env`:
   views, engaged views, average percentage viewed, subscribers per episode. If the API does
   not give "viewed vs swiped away", the report says so and uses what is available.
4. `docs/virality-model.md` is the written model (F1), updated by the weekly note.

## Consequences
- No cost; quota is far from the limit. TikTok data comes later, by a new ADR.
