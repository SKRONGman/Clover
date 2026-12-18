"""
playoff.py - the number beside a College Football Playoff team is its SEED.

Every other college team shows its AP rank. A playoff team is known by its
seed (Boise State was AP 21 and seed 12 in 2026), so showing the AP number
there reads as wrong. CFBD has no seed list. It does carry the committee's
final ranking, and the bracket fixes the rest:

  - the first round is the only postseason round played on campus, and its
    hosts are seeds 5-8 in committee order;
  - each host's opponent is the seed that adds up to 17 (5 v 12 ... 8 v 9);
  - the four best-ranked teams not playing that round hold the byes, seeds 1-4.

Seeds are worked out once, while all four first-round games are on the slate,
then kept in ratings.json ("cfp") for the later rounds. If the first round
cannot be read cleanly nothing is guessed and the AP rank stays.
"""
import cfbd

HOSTS = 4          # first-round games
LAST_SEED = 12


def seeds_from(games, ranks):
    """{school: seed} for the 12 playoff teams, or {} when unsure.
    games: the slate. ranks: the committee's final ranking {school: rank}."""
    hosts = [g for g in games if g.get("post") and not g.get("neutral")
             and ranks.get(g["home"], 99) <= LAST_SEED]
    if len(hosts) != HOSTS:
        return {}
    hosts.sort(key=lambda g: ranks[g["home"]])
    seeds = {}
    for i, g in enumerate(hosts):
        seeds[g["home"]] = HOSTS + 1 + i
        seeds[g["away"]] = LAST_SEED - i
    byes = sorted((t for t in ranks if t not in seeds), key=ranks.get)[:HOSTS]
    seeds.update({t: i + 1 for i, t in enumerate(byes)})
    return seeds if len(seeds) == LAST_SEED else {}


def rank(R, up, week, college_ok, force):
    """Put the seed on every playoff game in up. week: the newest poll week on
    file - the committee's final ranking is published with it. One CFBD call,
    once a season (the weekly full run re-asks)."""
    cfp = R.get("cfp") or {}
    cfp = dict(cfp) if cfp.get("season") == cfbd.SEASON else {"season": cfbd.SEASON}
    post = [g for g in up if g.get("post")]
    if post and week and college_ok and (force or not cfp.get("ranks")):
        got = cfbd.pull_rankings(cfbd.SEASON, [week], poll="playoff").get(week)
        if got:
            cfp["ranks"] = got
    if not cfp.get("seeds"):
        cfp["seeds"] = seeds_from(post, cfp.get("ranks") or {})
    R["cfp"] = cfp
    seeds = cfp["seeds"]
    for g in post:
        if g["home"] in seeds and g["away"] in seeds:
            g["home_rank"], g["away_rank"] = seeds[g["home"]], seeds[g["away"]]
