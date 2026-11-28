"""World hook presets, survey reports with wrong-but-certain readings, and per-cell resource prospects.

Our own numbers. Hooks set sea level, plate count and the latitude band before a world is generated;
the survey and prospect passes read a finished recipe folder (mesh.json, features.geojson) only."""
import json
import os
import random

# hook: sea-level shift (height units, + raises the sea), plates, lat_top, lat_bottom
HOOKS = {
    "archipelago": dict(sea=0.35, plates=18, lat_top=30.0, lat_bottom=5.0),
    "desert": dict(sea=-0.15, plates=8, lat_top=34.0, lat_bottom=16.0),
    "arctic": dict(sea=0.05, plates=10, lat_top=85.0, lat_bottom=58.0),
    "forest": dict(sea=0.0, plates=12, lat_top=56.0, lat_bottom=38.0),
    "mountain": dict(sea=-0.05, plates=20, lat_top=50.0, lat_bottom=30.0),
    "ocean": dict(sea=0.55, plates=14, lat_top=40.0, lat_bottom=10.0),
    "steppe": dict(sea=-0.25, plates=7, lat_top=52.0, lat_bottom=40.0),
    "swamp": dict(sea=0.15, plates=6, lat_top=28.0, lat_bottom=8.0),
}

FOREST = {"boreal forest", "temperate seasonal forest", "temperate rainforest", "tropical seasonal forest",
          "tropical rainforest"}


def _load(d, name):
    with open(os.path.join(d, name), encoding="utf-8") as f:
        return json.load(f)


def _dump(d, name, obj):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1)


def _names():
    import mpw_gen
    return [b[0] for b in mpw_gen.BIOMES]


def survey_report(d, pct, seed):
    """Player map of PCT% of land cells, with about one reading in twelve wrong but marked certain;
    the GM file has every surveyed cell's truth and flags the wrong ones. Writes survey_player.json
    and survey_gm.json."""
    if not 0 < pct <= 100:
        raise ValueError("--survey-report PCT must be in 1..100")
    m = _load(d, "mesh.json")
    names = _names()
    land = [c for c in range(len(m["x"])) if not m["ocean"][c] and m["lake"][c] < 0]
    rng = random.Random("survey|%d|%g" % (seed, pct))
    k = max(1, int(round(len(land) * pct / 100.0))) if land else 0
    seen = sorted(rng.sample(land, k)) if k else []
    nwrong = max(1, k // 12) if k else 0
    wrong = set(rng.sample(seen, nwrong)) if seen else set()
    player, gm = [], []
    for c in seen:
        truth = names[m["biome"][c]]
        read = truth
        if c in wrong:
            read = rng.choice([n for n in names if n not in (truth, "ocean", "lake")])
        cell = dict(cell=c, x=m["x"][c], y=m["y"][c], reading=read, confidence="certain")
        player.append(cell)
        gm.append(dict(cell, truth=truth, wrong=c in wrong))
    _dump(d, "survey_player.json", dict(kind="survey", surveyed_pct=pct, cells=player,
                                        note="every reading is reported as certain"))
    _dump(d, "survey_gm.json", dict(kind="survey-gm", surveyed_pct=pct, land_cells=len(land), cells=gm,
                                    wrong=sorted(wrong)))
    return dict(surveyed=len(seen), wrong=len(wrong), land=len(land))


def prospects(d, top=5):
    """Per land cell: fuel (wood, peat, coal) and ore prospects 0..1, cut by depletion near existing
    settlements (earlier settlers took the easy finds). Writes prospects.json."""
    m = _load(d, "mesh.json")
    names = _names()
    try:
        feats = _load(d, "features.geojson")["features"]
    except OSError:
        feats = []
    towns = [f["properties"]["cell"] for f in feats
             if f["properties"].get("kind") == "settlement" and f["properties"].get("cell") is not None]
    X, Y, H = m["x"], m["y"], m["h"]
    sp = float(m.get("sp") or 1.0)
    reach = 6 * sp
    rows = []
    for c in range(len(X)):
        if m["ocean"][c] or m["lake"][c] >= 0:
            continue
        b = names[m["biome"][c]]
        h = H[c]
        prec = float(m["prec"][c])
        wood = 0.9 if b in FOREST else (0.3 if b in ("savanna", "tundra") else 0.1)
        peat = round(min(1.0, max(0.0, (prec - 1000.0) / 1500.0)) * (1.0 if h < 0.15 else 0.2), 2)
        coal = round(max(0.0, 1.0 - abs(h - 0.08) / 0.12) * 0.7, 2)
        ore = round(min(1.0, max(0.0, (h - 0.25) / 0.6)), 2)
        dep = 0.0
        for t in towns:
            dd = ((X[t] - X[c]) ** 2 + (Y[t] - Y[c]) ** 2) ** 0.5
            if dd < reach:
                dep = max(dep, 1.0 - dd / reach)
        keep = 1.0 - 0.7 * dep
        r = dict(cell=c, x=X[c], y=Y[c], fuel=dict(wood=round(wood * keep, 2), peat=round(peat * keep, 2),
                                                   coal=round(coal * keep, 2)),
                 ore=round(ore * keep, 2), depletion=round(dep, 2))
        r["score"] = round(max(r["fuel"].values()) + r["ore"], 2)
        rows.append(r)
    best = [r["cell"] for r in sorted(rows, key=lambda r: (-r["score"], r["cell"]))[:top]]
    _dump(d, "prospects.json", dict(kind="prospects", cells=rows, best=best, settlements=len(towns)))
    return dict(cells=len(rows), best=best)
