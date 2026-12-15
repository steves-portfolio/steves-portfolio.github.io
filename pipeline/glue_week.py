"""Glue Guy of the Week: rank NBA players for one Mon-Sun window.

Usage: python3 pipeline/glue_week.py <nba player_box_2027.parquet> <start YYYY-MM-DD> <end YYYY-MM-DD> <out.csv>

Score = how well the model likes his play THIS WEEK (65%) + over the SEASON so far (35%).
Both use the backbone-study skills, each weighted by how well it carries from college to the NBA
(Spearman, research/pipeline_backbone/README.md): blocks .83, offensive rebounds .82, assists .77,
defensive rebounds .76, 3-point attempt rate .73, steals .66, free-throw rate .59.
Points count for nothing; turnovers and fouls cost a little; winning and +/- add a little.
Eligible: 2+ games and 50+ minutes in the week, and above average (z > 0.5) in 3+ of the 7 skills.
v2 (Dec 14, 2026, Steve's ask: the list was all bigs): every skill, turnovers and fouls are scored 60% against his OWN
position group (G / F / C from ESPN) and 40% against the whole league, so a guard's assists, steals and blocks count
against other guards and a center's rebounds against other centers. Weights unchanged; winning and +/- stay league-wide.
Check on 4 weeks (Nov 16 - Dec 13): v1 top 15 averaged 9 centers and 2 guards; v2 gives 3-5 centers and 4-6 guards.
Weekly rates are blended toward the player's season rate (60-minute prior) so one game can't carry it.
"""
import sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

box, start, end, out_csv = sys.argv[1:5]
NUM = ['minutes', 'points', 'offensive_rebounds', 'defensive_rebounds', 'assists', 'steals', 'blocks', 'turnovers', 'fouls',
       'field_goals_attempted', 'three_point_field_goals_attempted', 'free_throws_attempted', 'plus_minus']
WT = {'blk36': .83, 'orb36': .82, 'ast36': .77, 'drb36': .76, 'tpar': .73, 'stl36': .66, 'ftr': .59}
PRIOR = 60.0

d = pq.read_table(box).to_pandas()
d = d[(d.season_type == 2) & (d.did_not_play != True)].copy()
for c in NUM:
    d[c] = pd.to_numeric(d[c], errors='coerce').fillna(0)
d = d[d.minutes > 0]
d['win'] = d.team_winner.astype(bool).astype(int)
gd = pd.to_datetime(d.game_date)
d = d[gd <= end]                      # season = everything up to the end of the window
wk = d[pd.to_datetime(d.game_date) >= start]


def agg(x):
    return x.groupby('athlete_id').agg(name=('athlete_display_name', 'last'), team=('team_abbreviation', 'last'),
                                       pos=('athlete_position_abbreviation', 'last'), gp=('game_id', 'nunique'),
                                       wins=('win', 'sum'), starts=('starter', 'sum'), **{c: (c, 'sum') for c in NUM})


def z(s):
    return (s - s.mean()) / s.std()


POS_SHARE = 0.6   # 60% vs. his position group, 40% vs. the whole league


def zpos(s, grp):
    """Skill z-score: 60% within his position group (G / F / C), 40% league-wide."""
    return POS_SHARE * s.groupby(grp).transform(lambda x: (x - x.mean()) / x.std()) + (1 - POS_SHARE) * z(s)


def group(T):
    return T.pos.fillna('F').map(lambda p: 'C' if 'C' in p else ('G' if p.startswith('G') or p in ('PG', 'SG') else 'F'))


def features(T, base=None):
    """Per-36 rates; if base (season totals) is given, blend toward it with a 60-minute prior."""
    F = pd.DataFrame(index=T.index)
    pairs = {'blk36': 'blocks', 'orb36': 'offensive_rebounds', 'ast36': 'assists', 'drb36': 'defensive_rebounds',
             'stl36': 'steals', 'tov36': 'turnovers', 'pf36': 'fouls'}
    for k, c in pairs.items():
        if base is None:
            F[k] = T[c] / T.minutes * 36
        else:
            F[k] = (T[c] + PRIOR * base.loc[T.index, c] / base.loc[T.index, 'minutes']) / (T.minutes + PRIOR) * 36
    src = base.loc[T.index] if base is not None else T
    fga_s = src.field_goals_attempted.clip(lower=1)
    F['tpar'] = (T.three_point_field_goals_attempted + 20 * src.three_point_field_goals_attempted / fga_s) / (T.field_goals_attempted + 20)
    F['ftr'] = (T.free_throws_attempted + 20 * src.free_throws_attempted / fga_s) / (T.field_goals_attempted + 20)
    return F


def glue(F, T):
    g = group(T)
    return (sum(w * zpos(F[k], g) for k, w in WT.items()) - 0.4 * zpos(F.tov36, g) - 0.2 * zpos(F.pf36, g)
            + 0.3 * z(T.wins / T.gp) + 0.15 * z(T.plus_minus / T.gp))


S, W = agg(d), agg(wk)
W = W[(W.gp >= 2) & (W.minutes >= 50)].copy()
FW = features(W, S)
W['week_glue'] = glue(FW, W)
W['skills_up'] = sum((zpos(FW[k], group(W)) > 0.5).astype(int) for k in WT)

S2 = S[S.minutes >= 150].copy()      # season pool: 150+ minutes
S2['season_glue'] = glue(features(S2), S2)
S2['season_rank'] = S2.season_glue.rank(ascending=False, method='min')
W = W.join(S2[['season_glue', 'season_rank']], how='left')
W['season_glue'] = W.season_glue.fillna(W.season_glue.min())
W['score'] = 0.65 * z(W.week_glue) + 0.35 * z(W.season_glue)

W = W[W.skills_up >= 3].sort_values('score', ascending=False)
W['rank'] = range(1, len(W) + 1)
per = lambda c: (W[c] / W.gp).round(1)
out = pd.DataFrame({'rank': W['rank'], 'name': W.name, 'team': W.team, 'pos': W.pos, 'gp': W.gp, 'wins': W.wins,
                    'starts': W.starts, 'mpg': (W.minutes / W.gp).round(1), 'pts': per('points'),
                    'orb': per('offensive_rebounds'), 'drb': per('defensive_rebounds'), 'ast': per('assists'),
                    'stl': per('steals'), 'blk': per('blocks'), 'tov': per('turnovers'), 'pm': per('plus_minus'),
                    'skills_up': W.skills_up, 'week_glue': W.week_glue.round(2), 'season_glue': W.season_glue.round(2),
                    'season_rank_of_pool': W.season_rank.fillna(len(S2)).astype(int), 'score': W.score.round(2)})
out.to_csv(out_csv)
print(f"window {start}..{end}: {len(out)} ranked (season pool {len(S2)} players with 150+ min)")
pd.set_option('display.width', 250)
print(out.head(25).to_string())
