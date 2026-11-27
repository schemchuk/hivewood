# 001 — Viral scan (pass 1 and pass 2 part A, 2026-11-27)

Goal (interview, rounds 1-2): find the niche and the kind of heroes for simple, almost
schematic Ukrainian-language cartoons on YouTube Shorts (TikTok second) that can reach YouTube
monetization and then at least 1000 EUR per month by about 2027-05-27.

Status: pass 1 of the scan. Facts are marked with their source. Hypotheses are marked
**Hypothesis** and still need pass 2.

## 1. Rules of the game (what changes the target)

### 1.1 YouTube Partner Program for Shorts changes on 2027-02-01

Source: YouTube blog, "New opportunities to earn and changes to the YouTube Partner Program",
published 2026-08-10
(https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/).

- From 2027-02-01, Shorts ad and subscription revenue sharing needs 10M qualified Shorts views
  in the last 90 days. Below that, a channel stays in YPP but earns nothing from Shorts until
  it crosses 10M again.
- New creators applying for YPP need 20M qualified Shorts views in the last 90 days.
- Below the threshold, new incentive programs: bonuses for YouTube Shopping, brand-deal
  incentives, "earnings boosts for starting and growing trends".

**Consequence:** milestone 1 from the interview ("10M views in 90 days") is the old rule.
A new Hivewood channel will apply after 2027-02-01, so it needs **20M qualified Shorts views
in 90 days**, about 220K per day on average.

### 1.2 Inauthentic content

Source: YouTube channel monetization policies (https://support.google.com/youtube/answer/1311392).

- "Repetitious content" was renamed "inauthentic content" (July 2025); it was never
  monetizable. YouTube splits it into generic or repetitive content, unsatisfying or
  off-putting content, and AI personas on sensitive topics.
- Explicitly allowed: "a Short that puts your own personalized spin on a trend".
- Reused content (clips, compilations, re-dubs of someone else's cartoons) is reviewed
  separately. Re-dubbed Simpsons, SpongeBob or Barboskiny clips are out for us.

**Consequence:** one recognisable voice and recurring characters protect monetization.
Template-identical mass uploads (3000 static joke cards) are the risk zone.

### 1.3 Money per view

- Shorts RPM by audience country, from AIR Media-Tech data on 274 channels (via Mubert,
  updated 2026-11-21): US $0.328, Australia $0.193, UK $0.166, Canada $0.165 per 1000 views.
  No Ukraine figure found yet.
- General ranges reported by creators: $0.03-0.10 per 1000 Shorts views (miraflow.ai, 2026).
- Rough math: 1000 EUR per month from Shorts ads alone means about 10-30M views per month
  at $0.03-0.10 RPM, every month. Ukrainian-audience RPM is likely at the low end
  (to verify in pass 2).

### 1.4 TikTok

- Postpilot sends TikTok videos as drafts only (`../postpilot/docs/publishing-contract.md`).
- TikTok Creator Rewards runs in 8 countries: US, UK, France, Germany, Japan, South Korea,
  Brazil, Mexico. Ukraine is not one of them (monetizednow.com, 2026). An account based in
  Germany is eligible by country. Other conditions (account age, followers, video length)
  are to be checked in pass 2.

## 2. What the Shorts algorithm rewards (the virality model, draft)

Sources: Metricool 2026 YouTube Study (799,718 videos, 71,177 accounts); 1of10.com Shorts
analytics guide (2026); Toptal creator guide on Shorts length (2026).

1. **Viewed vs swiped away** is the master metric: the stay-or-swipe decision happens in
   the first 1-2 seconds. Feed autoplay, no thumbnail click.
2. **Retention and loops**: under 30 s, 100%+ average viewed is common because of replays.
   Average watch per Short in 2026: about 16 s.
3. **Length**: many top Shorts sit at 20-40 s; very short clips (4-5 s) loop the most.
4. **Payoff**: viewers must be glad they watched; clickbait without payoff gets throttled.
5. **Clear topic** in one glance, so both viewer and system know who it is for.
6. **Lifetime**: most views in the first 3 days; evergreen topics keep earning for months.
7. Shorts feed brings about 62% of organic views; subscribers about 11%.

## 3. Ukrainian-language Shorts: live data (YouTube search, region UA, 2026-11-27)

Method: YouTube search via Firecrawl's youtube-com provider (Shorts filter, gl=UA, hl=uk),
then each interesting channel's Shorts sorted by popularity, then video details.
Queries: смішний мультик, мультик українською, анімація гумор озвучка, гумор українською
анімація, мультик про село українською, анекдот мультик українською, смішна анімація кіт.

| Channel | Subs | What it is | Top Shorts |
| --- | --- | --- | --- |
| Жартую за гроші | 46.6K, 3.2K videos | Static card: caricature + speech bubbles, a short Ukrainian joke (often about Putin), music, **4 s** | 8.5M, 5.4M, 4.7M, 4.1M, 3M |
| АНЕКДОТИ.ХА.ХА | 2.2K, 385 videos | Same static-joke format, **5 s**, "далі буде" | 1.4M, 761K, 302K |
| Stefanichka | 631K, 660 videos | Live action, village family sketches | 10M, 9.7M, 8.6M (49 s) |
| Груповий Ефект | 2K, 54 videos | Simpsons clips with Ukrainian everyday captions (reused content) | 355K, 296K, 178K |
| Котяча логіка | 1.1K, 14 videos | Flat simple cartoon: "why does your cat ..." | 188K, 54K, 47K |
| OopsToons | 460, 23 videos | Simple 2D AI animation, one character | 92K, 73K, 49K |
| Місто Абсурду | small | Animated absurd everyday gags, UA/RU/EN titles | 33K, then ~2-5K |
| Стів (stickman) | 15, 15 videos | Stickman series, everyday gags | ~1-1.6K each |
| МультЖарти UA | 53 | Animated jokes | under 2K |

Observations:
- Demand is strong for **Ukrainian jokes (анекдоти)**, **village family humour** and
  **political satire of the enemy**. The biggest hits there are static cards or live action,
  not animation.
- Animated Ukrainian comedy Shorts are rare and mostly small. Simple flat animation can still
  reach 100-200K on a tiny channel when the topic is clear (Котяча логіка, OopsToons).
- The very short joke card (4-5 s) loops and reaches millions with a few thousand
  subscribers. It is also the format closest to "repetitive content".
- The Russian-language segment is far bigger (Russian AI parodies of Barboskiny: 2-5M), but
  it is off-limits by language choice and by reused IP.

## 4. Hypothesis: the golden needle (to test in pass 2)

**Hypothesis:** an animated Ukrainian joke and village micro-sitcom. A few recurring village
characters (for example a кум and a кума, a дід, a cunning neighbour) act out a short joke in
8-20 seconds, simple flat animation, a loop ending, in Volodymyr's turns of phrase
(Podervianskyi, Ilf and Petrov, Ostap Vyshnia), with satire of the enemy as one of the topics.

Why:
- It joins the three proven demands in the UA segment (jokes, village, satire) with a format
  that almost nobody animates.
- Recurring characters and one voice answer the inauthentic-content rule.
- Simple flat animation fits the cheapest Claude subscription.

Risks:
- Political jokes can get limited ads (advertiser-friendly rules), and every joke must pass
  "nothing that makes Volodymyr blush".
- Classic jokes are public folklore, but retelling the same joke as other channels do is not
  an original spin. The angle must be ours.
- Ukrainian-only audience may not reach 20M views in 90 days. Pass 2 must count this.

## 5. Pass 2 (next)

1. RPM for Ukrainian audiences; and where Ukrainian viewers are (Ukraine, Germany, Poland).
2. More samples: 50-100 top Ukrainian comedy Shorts of the last 90 days, with length, hook,
   format, views per subscriber.
3. TikTok: the same niche on Ukrainian TikTok; Creator Rewards conditions for a German account.
4. Check whether the joke-card channels are monetized (risk of repetitive content).
5. Turn section 2 into a scored checklist (the virality model) to judge each script before
   production.
6. Two or three test script ideas in the chosen niche, for Volodymyr to judge.

## 6. Pass 2, part A: money and satire (2026-11-27)

### 6.1 Ukrainian audience pays little

- Dynamoi, all YouTube formats: $0.111 per 1000 views from Ukraine viewers
  (2025-11-22 to 2026-11-20), rank 78 of 86 markets; all-market average $1.07
  (https://dynamoi.com/data/youtube-adsense-rpm/ua). Shorts pay a fraction of that.
- Monetiz (2026-11-18): no public Shorts RPM for Ukraine; general Shorts estimates
  $0.02-0.20 per 1000 views. Creators get 45% of their share of the Shorts pool
  (https://monetiz.space/en/blog/youtube-shorts-pay-per-1000-views/).
- Monetiz itself pays UAH 9 per 1000 views from Ukraine for videos made to a brand brief,
  2,000-100,000 paid views per video, no subscriber minimum. That is direct pay from brands,
  several times the Shorts pool at low RPM.

**Math:** at $0.02-0.05 per 1000 Ukrainian Shorts views, 1000 EUR per month needs roughly
20-50M views every month from ads alone.
**Conclusion:** Shorts ads alone will not reach 1000 EUR per month in six months with a
Ukrainian audience. Shorts are the audience engine; the money has to come from a mix: Shorts
pool after YPP, brand integrations (direct or via a platform such as Monetiz), viewers abroad
(the diaspora in Germany and elsewhere pays more per view), and later long-form compilations
(long-form RPM is several times higher).

### 6.2 TikTok Creator Rewards

Sources: creatorsagency.co, aureliatalent.com, shortfast.com (all 2026).
- 18+, personal account, at least 10,000 followers, 100,000 views in the last 30 days,
  account based in an eligible country (Germany is one).
- Only original videos of at least one minute earn rewards. Shorter clips still grow
  followers and views.
**Consequence:** TikTok money needs a second format: 60+ second compilations or longer
episodes. Short Shorts feed the audience.

### 6.3 Satire and ads

Source: YouTube advertiser-friendly content guidelines
(https://support.google.com/youtube/answer/6162278).
- Can earn ads: "criticizing an individual's or group's opinion, views, or actions without
  any incendiary or demeaning intent"; satire or comedy "may be exempt", but stating comedic
  intent is not enough.
- Limited or no ads: content that "focuses on shaming or insulting an individual",
  "malicious personal attacks". A channel can lose ads entirely if most of its content is
  unsuitable.
- Hate against a nationality is never advertiser-friendly: the joke targets the man and his
  deeds, never Russians as a people.

**Consequence:** Putin as the чорт works best as a recurring guest who loses to village
wit, not as the focus of every Short. Most episodes stay plain village humour, which is safe
for ads. Political episodes may get the yellow icon; that is acceptable in a minority.

## 7. Pass 2, part B: recent sample (2026-11-27)

Method: 10 YouTube Shorts searches (gl=UA, hl=uk), mostly limited to the last month:
анекдот українською, гумор українською, смішно село, кум кума анекдот, путін чорт мультик,
приколи українською, дід баба смішно, мультфільм гумор дорослих українською, жарти про
русню, смішна анімація. 117 results, 96 unique Shorts.

Limitation: search ranks by relevance, not by views, so this shows what is findable, not
the true top. The YouTube provider has no "most viewed Shorts" filter.

Findings:
- Last month's best in the sample: 100-170K views (Жартую за гроші again on top, a
  compilation of jokes, a Квартал 95 clip). Recent Ukrainian comedy Shorts mostly sit at
  5-100K.
- The dominant formats are: (1) a joke as a text card over a picture, (2) **AI-photoreal
  "people"** (a fake grandad in a vyshyvanka, a fake soldier, a fake husband) with the joke
  as captions or voice, (3) clips from TV comedy. Real cartoon animation is almost absent.
- Village pair "Дід і Баба" exists as AI-photoreal stills (UCmJ594M: 32K, 19K, 17K), promoting
  a website. Mother-in-law (теща) jokes are a steady sub-genre (53-59K).
- The query "путін чорт мультик" found nothing notable: the folk-devil Putin in animation is
  an empty spot.

**Consequence:** the gap from pass 1 is confirmed. Demand for Ukrainian jokes and village
humour is steady, the supply is static cards and AI-photoreal stills, which are exactly what
YouTube calls generic or repetitive. A real cartoon with recurring heroes and a real human
voice stands apart on both counts: originality and authenticity.

## 8. Test ideas (format check, not final jokes)

Three loglines to judge the format: 10-20 s, one scene, a loop ending, Volodymyr's voice.

1. **Щука.** Дід ловить щуку, щука: «Відпусти, виконаю бажання». Дід: «Хай світло вимикають
   за графіком, а не за настроєм». Щука, після паузи: «Діду, я щука, а не міністр». Дід
   закидає вудку знову (loop).
2. **Чорт на ярмарку.** Чорт зі знайомою мордою пропонує бабі обміняти корову на «вічну
   дружбу». Баба: «Дружбу ми вже раз брали. Досі паркан лагодимо». Чорт зникає в диму,
   корова: «Му» (loop: дим, і чорт з'являється знову, з новою пропозицією).
3. **Кум і теща.** Кум клеїть оголошення «Продам санки». Кума: «Навіщо? Теща ж тільки
   приїхала». Кум: «Тому й продаю: хай пішки йде, звідки приїхала» (fits the теща genre;
   loop on the poster).

## 9. Decision after the scan (2026-11-27)

Volodymyr chose: humour as a **village micro-sitcom with recurring heroes**. Anecdote data
above stays as evidence of demand; scripts build situations from the heroes' characters
instead of retelling known jokes. The test loglines in section 8 are format checks only.

## 10. Still open

- Ukrainian TikTok in the same niche.
- Whether the joke-card channels are monetized.
- After Volodymyr picks the format: the scored virality checklist (section 2) for the spec.
