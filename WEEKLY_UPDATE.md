# Weekly portfolio update (every Wednesday)

Live site: https://stevetrombetta-analytics-portfolio.netlify.app/
Netlify project: https://app.netlify.com/projects/stevetrombetta-analytics-portfolio/overview

## What updates
| Project | Source | Script | Notes |
| --- | --- | --- | --- |
| 01 College basketball | sportsdataverse team_box_2027.parquet | cbb_refresh.py | Waits until the median team has 5 games (mid-Nov); until then the 2025-26 final ratings stay up |
| 02 NBA draft board + Rookie Report | sportsdataverse player_box_2027.parquet | rookie_refresh.py | Season tips off Oct 20, 2026; before that the page shows a countdown |
| 03 NFL receivers | nflverse ngs_receiving.csv.gz | refresh.py --ngs | |
| 04 NHL defensemen | MoneyPuck skaters CSV (Chrome download) | refresh.py --mp | |

The "answer" text and Unsung Hero cards are computed on the page from the data, so they update on their own.

## Folder layout (Desktop > Project Portfolio > website source)
- src/        page pieces: body.html, style.css, app.js, quad.js
- data/       teams.txt + cbb.json (college), draft.txt (draft), rookies.json (rookie report), quad.json (NFL + NHL)
- data/teams_2025-26_final.txt  backup of last season's final college ratings
- build.py    stitches everything into dist/index.html (the file that gets published)

## Steps
1. Downloads (device shell has GitHub access):
   B=https://github.com/sportsdataverse/sportsdataverse-data/releases/download
   curl -sSL -o ~/team_box_2027.parquet $B/espn_mens_college_basketball_team_boxscores/team_box_2027.parquet
   curl -sSL -o ~/player_box_2027.parquet $B/espn_nba_player_boxscores/player_box_2027.parquet
   curl -sSL -o ~/ngs_receiving.csv.gz https://github.com/nflverse/nflverse-data/releases/download/nextgen_stats/ngs_receiving.csv.gz
   (A 404 / 9-byte file means that season hasn't started; skip that step.)
2. NHL: on moneypuck.com/data.htm in Chrome, fetch('/moneypuck/playerData/seasonSummary/2026/regular/skaters.csv') and save to Downloads.
3. pip install --user pyarrow   (if parquet reading fails)
4. python3 cbb_refresh.py --box ~/team_box_2027.parquet --season 2026-27
   python3 rookie_refresh.py --box ~/player_box_2027.parquet
   python3 refresh.py --ngs ~/ngs_receiving.csv.gz --mp <newest moneypuck_skaters_2026*.csv in Downloads>
   python3 build.py
5. Publish dist/index.html on Netlify ("Drop a folder, .zip, or HTML file"), then check the live site.

## Consistency rules (added Oct 15, 2026)
- refresh.py checks the new data before saving it (no duplicate players, values in sane ranges, row counts didn't collapse, weeks/games never go backwards). If it prints VALIDATION FAILED it exits without changing anything: DO NOT publish that week; report the reason.
- Every successful refresh saves a full copy of the data to data/history/YYYY-MM-DD/, so past weeks are never overwritten.
- "What I found" and the Unsung Hero cards are computed once from the official weekly cut (the default view: WRs 4+ targets per game, TEs 3+, defensemen 18+ min per game in half their team's games). Moving sliders or switching seasons only changes the chart, so the answer only changes when the weekly data changes.
- Hero log: data/history/heroes.csv (date,sport,candidate,hero). After publishing, append 4 lines (cbb, nba, nfl, nhl) using each '.verdict' box's data-candidate and data-hero attributes on the live page (#vCBB, #vDraft, #vNFL, #vNHL). The page uses this log for the 2-week hold rule (a new hero must lead two refreshes in a row) and the "Previous heroes" line.
- NFL target share and EPA per target come from nflverse's official season stats (stats_player_reg_2025/2026.parquet), passed to refresh.py with --stats. Yards per route run is NOT used: nflverse has no 2026 route (participation) data.
- NHL hits, blocks, takeaways and giveaways come from the same MoneyPuck file (current season only; 2025-26 shows a dash).
- The NHL hover trend line is built from the weekly snapshots in data/history, so it fills in one point per week.
- Build only from this folder. It is the single source of truth.

## Draft model v2 (Oct 17, 2026)
- The 2026 draft board is scored offline by draft_model/draft_model.py (position groups guards/wings/bigs, prior-season blend under 450 minutes, age = ~29% of score). It does not change weekly; rerun only if the method changes: python3 draft_model/draft_model.py --box-dir <folder with mbb_pb_2023-2026 + nba_pb_2025-2026 parquet>.
- Backtest on the 2024 + 2025 classes is saved to data/draft_backtest.json and shown on the site (v2 0.22 vs. v1 -0.02 vs. draft order 0.49).
- The old v1 board is kept at data/history/draft_v1_before_model_v2.txt. The NBA hero log was reset when the model changed.

## Pre-publish check + NBA early-season fix (Oct 22, 2026)
- NBA card: until 5 college draftees have 3+ NBA games, the card keeps the draft-board view (model steals/reaches) and the model's late-round hero, with that player's NBA games so far. After that it switches to the model-vs-scouts scoreboard. If no late pick (20+) has 3+ games yet, the hero falls back to the draft-board pick, so the card is never empty. Old version saved at data/history/app_before_2026-10-22.js.
- check_build.py renders dist/index.html in headless Chromium (run in the cloud container, which has Playwright) and fails if any chart is missing, any Unsung Hero card is empty, any list is empty, any card lacks data-candidate/data-hero, there are JS errors, or the page's NFL weeks / NHL games don't match data/quad.json. Never publish when it fails.
  python3 check_build.py dist/index.html --expect-nfl-weeks <N> --expect-nhl-gp <N>
- The weekly run always sends Steve a notification with the result.

## Self-hosted logos + image fallbacks (Oct 22, 2026)
- Why: on Oct 22 the Canucks logos showed as broken images because ESPN's logo CDN briefly failed in the visitor's browser.
- All team logos (365 college, 30 NBA, 32 NFL, 32 NHL, Arsenal) are now embedded in the page from data/logos.json (built in by build.py as LOGOS). The page no longer loads team logos from ESPN at all.
- src/logos.js: if any image still fails (headshots, or a team not in the pack), it retries once, then shows a neat team-code badge (logos) or falls back to the team logo / hides it (headshots). The browser's broken-image icon never shows.
- check_build.py now also fails if any team logo the page uses is missing from data/logos.json (e.g. a new team code), and lists the missing "league/id" keys.
  Fix: set KEYS in logo_pack_snippet.js to those keys, run it in Chrome on the live site (saves Downloads/portfolio_logos_add.json), then
  python3 add_logos.py "$HOME/mnt/Downloads/portfolio_logos_add.json" && python3 build.py, and re-run the check.
- Files before this change: data/history/before_logo_pack_2026-10-22/.

## NBA current teams (Oct 22, 2026)
- Why: the draft board used draft-night teams only, so players traded later showed the wrong team (Koa Peat showed Mavericks, he's on the Suns; 7 draftees in all).
- Each draftee's team is now: team in his latest NBA game (rookies.json) > ESPN current roster (data/nba_teams.json) > draft-night team (NBA_PICK in src/app.js). Traded players show "(drafted by X)".
- Weekly step (before build.py): in Chrome open https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams, run nba_rosters_snippet.js, then
  python3 nba_teams.py "<newest nba_rosters*.json in Downloads>"   (prints any team changes; exits 1 if the roster file looks broken)
- check_build.py fails if any draftee shows a team different from his latest game/roster, or if data/nba_teams.json is missing or more than 9 days old.

## Oct 29, 2026: back to the published version + moved to GitHub
- The Oct 25 brainstorm changes (college v2 + predictions, 2027 prospects, project index) were never published and are NOT part of the site. Steve decided to stay with the published (Oct 22) version and only update data.
- The source folder was rebuilt from the live page, so build.py reproduces the published site exactly. Brainstorm files are kept in "older site versions/brainstorm version 2026-10-25 (source)" and website source/brainstorm_only/ (not in the repo).
- College: cbb_refresh.py is the v1 script again: python3 cbb_refresh.py --box <team_box_2027.parquet> --season 2026-27 (keeps 2025-26 final until the median team has 5 games). No --sched, no prospects step.
- Hosting moved from Netlify (15 credits per publish) to GitHub Pages (free):
  Repo: https://github.com/steves-portfolio/steves-portfolio.github.io
  Site: https://steves-portfolio.github.io/
  build.py now also writes docs/index.html; GitHub Pages serves main branch /docs.
- Publishing = uploading the changed files to the repo (main branch) and committing; Pages republishes in about a minute. Try bigger changes on a separate branch first.
- The old Netlify site stays up with the Oct 22 data until Steve decides what to do with it.

## Nov 7, 2026: renamed to Steve's Portfolio
- GitHub account renamed steves-sports-analytics -> steves-portfolio; repo renamed to steves-portfolio.github.io.
- New site: https://steves-portfolio.github.io/  (the old steves-sports-analytics.github.io link no longer works; GitHub doesn't redirect Pages sites)
- Page title is now "Steve's Portfolio · Steve Trombetta"; header still shows Steve Trombetta. Data and layout unchanged.
- Files before the rename: data/history/before_rename_2026-11-07/.

## Nov 10, 2026: take headlines, Called It, college deep-dive lists
- Removed: every "coming next" placeholder (Premier League) and the college Matchup projector.
- Headlines are takes, auto-written from the data each build (question stays as the small line underneath):
  NBA: "The scouts are cooking my model." / "My model is cooking the scouts." / coin flip if the two rank correlations are within 0.03.
  College: "<top fraud> is a fraud. <top sleeper> is better than you think." ONLY on current-season ratings. While data/cbb.json has final=true (last season), the plain question stays and the lists use neutral labels. Steve's rule: no takes until the median team has 5 games.
- College card lists (3 each): Frauds, Sleepers (well-known programs), Mid-majors that can hang (best-rated teams outside that list), Paper tigers (mid-majors with a top-50 record, bottom-half schedule, rated 25+ spots below their record).
- cbb_refresh.py now writes "tracking" (games, median games, need) into data/cbb.json while it waits for 5 games; the page shows it as progress. Upload data/cbb.json each week.
- NBA "Called it: struggling" (v1), in src/app.js draftVerdict. Sample = college draftees with 3+ NBA games, full college seasons only. Ranks inside that sample:
  modelGap = model rank - draft rank (need >= 4), miss = Game Score rank - draft rank (need >= 3). Sort by min(modelGap, miss), ties to the higher pick, top 3.
  The names are in #vDraft data-called. Only tune the thresholds with Steve's OK, and note any change here.
- Files before this change: data/history/before_takes_2026-11-10/ and data/history/before_remove_coming_2026-11-10/. Preview copy: ../preview work 2026-11-10 (safe to ignore).
- College hoops END GOAL (Steve, Nov 10): help as much as possible for March Madness. Track every team through the whole regular season, plus the signals that say how a team will do down the stretch. Build new college features toward that.

## Nov 11, 2026: The Pipeline (Steve's flagship project, planned, not built yet)
- Pitch: "I follow every draft prospect from his first college game to his third NBA season, and grade my own model along the way."
- Lenses: glue guy (skills that translate: rebounding, steals/blocks, assists, FT%, 3-pt rate) + market (rising / overhyped vs. consensus + Vegas). No Philly angle. No card content on the page.
- One page: take headline, Board (top ~60 from Ultimate Big Board consensus, credited) with model rank, translation score, archetype badge, stock-ticker sparkline; sleeper receipts (dated calls, graded); award race (POY + Freshman, "impact on a winner"); Steve's Guys (from Steves Notes.xlsx); NBA chapter (Rookie Report + 2024-26 class tracker, roles by minutes AND starts).
- Archetypes: data clusters, Steve names them and can override per player.
- Backbone study: which college archetypes become NBA players, drafted college players since ~2015.
- Steve's notes live in ../Steves Notes.xlsx (Prospects sheet). The refresh only reads it, never writes it.
- June 2027 = success if sleepers were called before their breakout, and rookie data proves which college skills translate.
- Odds key (odds_key.txt) still needed for the Vegas line.

## Nov 12, 2026: SITE REWORK. The Pipeline is now the only project on the site
- Steve is reworking the portfolio. The live site (docs/index.html) is now ONLY The Pipeline page. The old multi-sport site (college ratings, NBA draft board, NFL/NHL quadrants) is archived locally:
  ../older site versions/2026-11-12 multi-sport site (before The Pipeline).html and "...multi-sport site src". Its scripts (build.py, refresh.py, cbb_refresh.py, rookie_refresh.py, check_build.py) are NOT part of the weekly run any more. NEVER run build.py: it would overwrite docs/index.html with the old site.
- Page source: pipeline/render.py (HTML/CSS/JS template) + data/pipeline.json. Style: src/style.css.

### Weekly Pipeline refresh (every Wednesday)
1. Downloads (device_bash; a file under 1 KB is a 404, stop and report):
   B=https://github.com/sportsdataverse/sportsdataverse-data/releases/download; mkdir -p $HOME/dm && cd $HOME/dm
   for y in 2025 2026 2027; do curl -sSL -m 150 -o mbb_pb_$y.parquet $B/espn_mens_college_basketball_player_boxscores/player_box_$y.parquet; done
   curl -sSL -m 150 -o nba_pb_2027.parquet $B/espn_nba_player_boxscores/player_box_2027.parquet
2. Consensus board (Chrome): open https://ultimatebigboard.com/nba/2027/, collect the 60 player links (rank|slug|avg pick|row text) and save Downloads/ubb_nba_2027_<YYYY-MM-DD>.txt (see the Nov 11 session; header rank|slug|avg_pick|text). Copy it into pipeline/work/. If it fails, reuse the newest file in pipeline/work/ and say so.
3. python3 pipeline/board_refresh.py pipeline/work/<newest ubb file>
   - "NEED BIO" ids: in Chrome on https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball fetch /v2/sports/basketball/leagues/mens-college-basketball/athletes/<id> for each and append id:height:dob:class:position to pipeline/work/bio27.txt (comma separated), then rerun step 3.
   - "CHECK same-name matches": confirm the school matches the board; fix in ID_FIX if not.
3b. NBA rookie teams/status (Chrome): on https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba fetch /v2/sports/basketball/leagues/nba/athletes/<id> (+ its team $ref abbreviation) for every 2026-class pick and rewrite pipeline/work/nba_status.txt (id:team:status, comma separated, one comment line on top). This is how rookies with no NBA games still show their team (two-way deals, inactive, waived). Added Nov 12 after Steve caught Jayden Quaintance (Spurs) showing "not in NBA yet".
3c. NBA status notes (Chrome): fetch https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries and the athlete pages for every player in the 2026 class and the 2025/2024 first rounds with 0-2 NBA games; check G League / two-way / waived news for anyone not on the injury feed. Rewrite pipeline/work/nba_status_notes.txt (id|team|note), dropping notes for players now playing normally. check_pipeline.py fails if a 0-game player has no note. Added Nov 17 after Steve asked that "no NBA games" always say why (hurt, two-way/G League, free agent, back in college).
4. python3 pipeline/pipeline_build.py   (writes data/pipeline.json, logs official calls in data/pipeline_calls.csv once a player has 8+ games, snapshots data/history/pipeline/board_<date>.csv)
5. python3 pipeline/render.py data/pipeline.json src/style.css docs/index.html
6. Check (cloud container, Playwright): stage docs/index.html + pipeline/check_pipeline.py; python3 check_pipeline.py <staged index.html>. If it fails: publish nothing, notify Steve.
7. Publish (GitHub web upload, main branch): data (pipeline.json, pipeline_calls.csv), data/history/pipeline (new snapshot), pipeline/work (new ubb file, bio27.txt if changed), docs/index.html LAST. Confirm the live site shows the new "Updated" date.
8. Notify Steve: board movers (biggest model/expert gaps, any archetype that changed), new official calls, rookie leaders/laggards vs. slot, award race top 3.

### How the model evolves during the season (Steve's standing instruction: handle it as the data says)
- Archetype reads: position rule (only archetypes his position has produced) + 120-minute position prior. Lean < 150 min, faded < 8 games. Revisit the prior size in mid-December once most players pass 8 games; document any change here with the date.
- Official sleeper/caution calls lock at 8 games and are never edited afterwards; grade them at the draft and after the rookie year.
- Once college team ratings are live (median team 5+ games), weight the award race by opponent quality.
- Any model change = new version note here + the README in research/pipeline_backbone, and a short "what changed" line on the page.

### Nov 17, 2026: NBA section now has class tabs
- "Now in the NBA" has a 2026 / 2025 / 2024 tab switch (Steve's ask: more NBA presence, compact, nothing that clogs the page). Each tab = intro line, 6 mover cards (top 3 / bottom 3 vs. slot), and the sortable table. The two 2026 charts show only on the 2026 tab. The old "Year 2: the 2025 class" top-10 table is gone (the 2025 tab replaces it).
- 2026 = every college pick, both rounds (unchanged). 2025 and 2024 = the whole first round (picks 1-30), including pro-route/international picks ("No college data" badge). "Vs. slot" is ranked within the rows shown (3+ games).
- Code: pipeline/nba_classes.py (build_class), called from pipeline_build.py (adds "class2024" to pipeline.json). check_pipeline.py now requires 3 class tabs and 28+ rows for 2025/2024. Backups of the old render.py / check_pipeline.py are in pipeline/work/*_backup_2026-11-17.py.
- Preview-only files (not for upload): preview/pipeline_preview.html.
- Nov 17 (later): every 0-game (or nearly) player now shows WHY in the NBA tables, from pipeline/work/nba_status_notes.txt (injury, two-way/G League, waived/free agent, back in college). Egor Demin's ESPN id fixed (ID_FIX in nba_classes.py). Published the same night with data/pipeline.json = the Nov 12 board + NBA data through 2026-11-16.
- Nov 17 (later): Egor Demin fixed (BYU 2024-25: 10.6 ppg in 33 games, model archetype Volume Shooter). NBA tables now show each player's actual LAST college season (research/pipeline_backbone/data/college_final_season.csv, built by college_final_season.py; short seasons show "in N games", e.g. Quaintance 4 games at Kentucky, Coward 6 at Washington State). The archetype still uses the blended line. Audit: every college pick in the 2026 class and 2025/2024 first rounds matched against ESPN box scores (all match); all 100 NBA lines matched against ESPN player pages (all match). check_pipeline.py now fails on any "College stats missing" row.

## Nov 18, 2026: Steve's Guys headshots
- Steve's Guys player circles now show the ESPN NBA headshot (same source as the rookie table) inside the team-color circle; if the image fails, the initials show as before. Change is in pipeline/render.py (pp() + .gc .pp .gb img CSS). Published to GitHub (commit 4eb2d48).

## Nov 20, 2026: Steve's Guys takes + Cedric Coward
- Brooklyn take rewritten with Steve; added a Cedric Coward card (MEM, 2025 class, aid 4903027). Layout: first card full width, the rest two per row (.sg in pipeline/render.py). Published to GitHub (commit ee6f2cf).

## Dec 1, 2026: Glue Guy of the Week (new weekly feature, top of the page)
- One NBA player a week (NBA games only, any player, no scorer restriction). Steve picks from 5 candidates; nothing publishes without his OK.
- Scorer: python3 pipeline/glue_week.py <nba_pb_2027.parquet> <Mon> <Sun> <out.csv> (last Mon-Sun before the Wednesday run). Score = 65% this week + 35% season so far, both on backbone-study skill weights (blk .83, orb .82, ast .77, drb .76, 3PA rate .73, stl .66, FTr .59); points count for nothing. Eligible: 2+ games, 50+ min, 3+ skills above average.
- Candidates: from the top ~15, pick 5 that are fun, niche and interesting (Steve's rule), with different routes into the NBA. For each: verify the route (college / G League / overseas / undrafted / two-way / trades) on the web and find the stat that makes the "why" interesting (e.g. league rank in a skill that week).
- Ask Steve with the 5 (week line, why, route) BEFORE publishing. After he picks: write the take, 3 "why" bullets and the "How he got here" paragraph in Steve's voice (humanizer pass), append the week to pipeline/work/glue_week.json (newest last; fields: week, name, aid, team, color, pos, tag, take, line, why, route, sources), merge into data/pipeline.json ("glue"), render, check_pipeline, publish, sync the Desktop folder.
- Page: render.py #glue section (card: headshot, line, Why he's the pick, How he got here, Past picks). Steve removed "Also in the running" and the method note on Dec 1.
- Week 1 (Nov 24-30): Joan Beringer (MIN).
- Week 2 (Nov 30-Dec 6): Donovan Clingan (POR). Dec 7 refresh + pick published Dec 9: the Monday run couldn't publish (Claude in Chrome had no file-upload action that day), so nothing went live until Wednesday. First official calls logged Dec 7.

## Dec 1, 2026: refresh moved to Monday morning
- The weekly refresh (board, rookies, Glue Guy candidates) now runs every Monday at 7:38 AM ET instead of Wednesday, so each run covers the full Monday-Sunday week that just ended. Everywhere this file says Wednesday, read Monday.

## Dec 14, 2026: board duplicates + mid-December prior review
- Board duplicates: Ultimate Big Board listed two misspelled one-source copies of players already on the board (ivan-kharchenov = Ivan Kharchenkov, Arizona; obinna-ezekie = Obinna Ekezie, Louisville). The old de-dupe in board_refresh.py looked for "NO TEAM SUPPLIED" in the row text, but the saved board files have no row text, so it never fired. board_refresh.py now drops a fixed list of misspelled slugs (BOARD_DUPES) and prints what it dropped. Board = 58 real players this week. Backup: pipeline/work/board_refresh_backup_2026-12-14.py.
- Prior review (the mid-December check in "How the model evolves"): reran the archetype reads with the position prior at K = 120 / 60 / 30 / 0 minutes. Only freshmen with no prior season use it (30 on the board, median 241 college minutes, about half the 450 "solid" mark). 23 of 30 reads are the same at every K. The ones that move are coin flips (fit 0.03-0.06 between first and second archetype): Caleb Holt (Connector vs. Swiss Army Forward), Abdou Toure, Caleb Gaskins, Maximo Adams (Swiss Army Forward vs. Movement Shooter at K 60 or lower), plus Toni Bryant and Baba Oladotun only at K 0. Decision: keep K = 120. The prior is doing its job on the borderline reads and the samples are still small. Revisit once the median freshman passes 450 minutes (about mid-January). No model change, nothing on the page changes.
- Week 3 (Dec 7-13): Day'Ron Sharpe (BKN), Steve's pick, published Dec 14.

## Dec 14, 2026: Glue Guy scorer v2 (guards get a fair shot)
- Steve: the 5 candidates were all big men; there need to be guards too. Cause: glue_week.py z-scored every skill across the whole league, and blocks, offensive and defensive rebounds carry 3 of the 7 weights, so centers filled the top. In the 4 weeks Nov 16 - Dec 13 the old top 15 averaged 9 centers and 2 guards.
- Fix (pipeline/glue_week.py, POS_SHARE = 0.6): each skill, plus turnovers and fouls, is scored 60% against his own position group (G / F / C from ESPN) and 40% against the whole league. Weights unchanged; winning and +/- still league-wide. Same 4 weeks: the top 15 now has 3-5 centers and 4-6 guards. (Fully position-relative, 100%, swung too far: 1 center in the top 15 on two of the weeks.)
- Candidate rule: of the 5 sent to Steve, include at least 2 guards whenever the top 15 has them, still picked for an interesting why and different routes.
- Built in the cloud from the GitHub copy while Steve's computer was offline, then synced into the Desktop folder and published Dec 15. glue_candidates_2026-12-13.csv = old v1 list (the one Steve picked from); glue_candidates_2026-12-13_v2.csv = the same week on scorer v2.

- Dec 15: Past picks chips show only the week's start date (e.g. 11/24), Steve's ask, to save space. Change is wkStart() in pipeline/render.py; the full week still shows on the current pick. Backup: pipeline/work/render_backup_2026-12-15.py.
- Dec 15 (later): Glue Guy card shows the team logo under the week line (ESPN 500-dark logo, 96px, fills the empty panel space), the week line reads "Week of 12/7, 2026", and each past-pick chip shows name, team logo, start date (e.g. Donovan Clingan [POR logo] · 11/30). If a logo fails to load, the team abbreviation shows instead. Code: logo() and wkYear() in pipeline/render.py.

## Dec 21, 2026: weekly refresh notes
- Board duplicate: Ultimate Big Board added "davis-fogel" (Gonzaga, one source, pick 29) = a misspelled copy of Davis Fogle (Gonzaga, 14 sources). Added to BOARD_DUPES in board_refresh.py (backup: pipeline/work/board_refresh_backup_2026-12-21.py). Board = 57 real players.
- Kanon Catchings (Georgia) fell off the top 60 (consensus No. 78 on UBB, 3 of 22 sources still rank him). Real move, not a scraping miss.
- The run fired late (10:35 PM ET Monday = Tuesday in UTC). The device VM clock is UTC, so pipeline_build.py and render.py were run with TZ=America/New_York to keep "Updated" and the board snapshot on Monday's date. Do the same on any late run. (A first build had written board_2026-12-22.csv; it was moved to website source/_to_delete/.)
- The device VM needed `pip install pyarrow` before the parquet files could be read.
- No model change this week. No new official calls (nobody new crossed 8 games with a call).
- Week 4 (Dec 14-20): Collin Murray-Boyles (TOR), Steve's pick, published Dec 21. Candidates and write-ups: pipeline/work/glue_drafts_2026-12-20.json (scorer v2 list: glue_candidates_2026-12-20.csv).

## Dec 28, 2026: weekly refresh notes
- Board: same 60 names as Dec 21; the three known misspelled copies dropped (57 real players). UBB now has ivan-kharchenov (the misspelled copy) at No. 6; it is still dropped by BOARD_DUPES.
- NBA data through Sun Dec 27. Rookie teams/status (nba_status.txt) re-checked on the ESPN core API: no changes. Status notes updated (Jefferson and Bilodeau now playing for Brooklyn; Mitchell 3 appearances; Maliq Brown day-to-day, back; Knueppel ruled out Dec 28).
- New official calls (8+ games): Amari Allen caution (Volume Shooter, cons 13 / model 21), Bryson Howard sleeper (Movement Shooter, 40 / 30), Dame Sarr sleeper (Movement Shooter, 52 / 43).
- Archetype changes: Amari Allen Connector -> Volume Shooter; Cameron Williams Paint Anchor -> Swiss Army Forward; Caleb Gaskins and Maximo Adams Swiss Army Forward -> Movement Shooter (the coin-flip reads from the Dec 14 prior review).
- No model change. Published Dec 28 (data, board snapshot, pipeline/work files, docs/index.html last).
- Glue Guy week 5 (Dec 21-27): candidates Ausar Thompson, Dyson Daniels, Derrick White, Paul Reed, Walker Kessler sent to Steve. Drafts: pipeline/work/glue_drafts_2026-12-27.md; scorer list: glue_candidates_2026-12-27.csv.
- Week 5 (Dec 21-27): Ausar Thompson (DET), Steve's pick, published Dec 28.
