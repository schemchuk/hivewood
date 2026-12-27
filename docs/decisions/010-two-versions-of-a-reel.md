# 010. Two versions of a reel: one script, two builds, two releases

Status: ACCEPTED (2026-12-27, his word: 20-30 s for YouTube, 62-90 s for TikTok)

## Context
Spec F10. Reels of 21-29 s got about 1 000 views each on YouTube; the first two of 83-89 s got
218 and 249. TikTok pays only for videos over a minute. One length cannot serve both.

## Options
1. Two scripts a day: twice the writing and review, two stories to approve, the week's plan
   told twice.
2. Cut the short version out of the long video: free, but the shots, the camera and the
   music were planned for the long one, so it shows as a cut.
3. One script with some of its lines marked as the short version, built on its own.

## Decision
Option 3.

1. The writer flags lines (`short: true`); the code keeps their numbers in `episode.yaml` as
   `short`. A model flags a line reliably and miscounts a long list. Line 1 (the hook) and the
   last line (the payoff that loops) are always in it; the length is counted before voicing;
   the review marks the short version by itself, and a 0 sends the script back.
2. The short version is a derived episode, `<id>-short`, written under `work/`, never in
   `episodes/`: every step keyed by the episode's id (beats, director, assembly, check) builds
   it unchanged, next to the long one. It takes the long version's voice clips.
3. One preview message shows both, one tap approves both.
4. Two releases of postpilot's contract as it is (manifest `channels`): `reel/<id>` to TikTok,
   Facebook and Instagram, `reel/<id>-short` to YouTube. The queue has the episode once; it is
   `released` when both are out.
5. When `growth.yaml` sets a length that is itself short (30 s or less), no short version is
   asked for, and the reel goes everywhere as before.

## Consequences
- Two renders and two director's plans a day, one after the other: about twice the build time
  before the 08:00 preview and twice the `beats` and director runs on the subscription.
- No more ElevenLabs credits: the short version plays the long one's clips, bed and sounds (the
  director is given only those already made). The first trial, without that rule, made four
  new sounds for 200 credits.
- When no tempo makes the voiced short version 20-30 s long, it is dropped with a message to
  him and the long one goes everywhere: a day never stops on it.
- YouTube numbers (`stats/`) describe the short version, so they are read against its plan,
  timeline and length.
- The Sunday episode tells its moments from the short versions, or it would not fit 4-6 min.
