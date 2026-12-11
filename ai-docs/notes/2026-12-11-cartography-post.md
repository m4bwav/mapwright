# r/cartography post draft (2026-12-11)

Mark asked for a cartography post he can edit into shape: within the subreddit's rules, showing the range of maps the way the earlier showcase did (see [2026-12-06-reddit-showcase.md](2026-12-06-reddit-showcase.md)).

## Rules to confirm before posting

The subreddit's sidebar could not be read from here, so check it before posting. Assumed from nearby map subreddits:

- Original content, with the method stated. Say plainly that no image model drew these: they are procedural code plus open data. The optional `aistyle` pass is not used in any image.
- Disclose that you made the tool. Put the link in a comment, not the title. One post, no crossposting the same day.
- Credit data sources on real maps (Terrain Tiles on AWS Open Data, Natural Earth). Every gallery image already carries its credit line.
- If the sub has an "AI / algorithm" flair, use it. Procedural maps fall under it on r/FantasyMaps.
- Cartographers want craft talk, not a launch pitch. Lead with the design choices, ask for critique, and keep the feature list short.

## Gallery (20 images, in this order)

Lead with real places, because that audience judges them first. Then show the range.

1. Western Alps, relief look (real)
2. South Island, New Zealand (real)
3. Everest, night look (real)
4. Aegean, antique look (real)
5. Grand Canyon, contour look (real)
6. Scotland, swiss pale look (real)
7. Hawai'i (real)
8. Crater Lake (real)
9. The Elder Coasts, fantasy world, hand-drawn style (now with hand-inked lettering)
10. Elder region, a zoom into the world that keeps its coast and names
11. Broken Marches
12. Fantasy city with walls, bridges and docks
13. Old-school blue dungeon
14. Vellum dungeon
15. Lava cave
16. Battle map with a road
17. Swamp battle map
18. Star subsector
19. Star system chart
20. Ocean planet globe

Images and the command for each: https://github.com/m4bwav/mapwright/wiki/Gallery. Re-render 9 and 10 after the inked-lettering change lands.

## Title (pick one)

- Shaded relief, an antique atlas look and invented worlds from one open-source map tool: looking for critique on labels and relief
- 20 maps from code and open data (Alps to star charts). What would a cartographer fix first?

## Body

I've been building a map tool and would like a cartographer's eye on it. Every image here is code plus open data. Nothing was painted afterwards and no AI image model drew any of it.

**Real places (1 to 8).** Elevation from free Terrain Tiles (SRTM, GMTED, ETOPO1), lit from three directions and tinted by height. Rivers, lakes and coasts come from Natural Earth. The looks are relief, swiss pale, contour, antique and night. Label placement draws on Imhof's rules for positioning names. (Check which rules mapwright applies before posting.)

**Invented maps (9 to 20).** Worlds grow from tectonic plates, then erosion, rivers, climate and biomes. Towns are ranked by site and roads follow least-cost paths. A region map is a zoom that keeps the parent's coastline and names. The fantasy look draws its own mountains, hills, trees and shore ripples, and the letters now sit slightly off their baseline, the way hand-inked atlas lettering does. Then cities, dungeons, battle maps and star charts, to show the range.

Each map passes a set of checks before I keep it: rivers run downhill, no labels overlap or get cut at the edge, and rain shadows fall on the lee side.

What I'd most like criticism on:
- Label placement and type hierarchy
- Relief: is three-direction lighting too much?
- The antique and fantasy looks: what reads as fake?

## First comment

I made it. It's free and open source (MIT), written in Python with no dependencies. Gallery with the exact command for every image: https://github.com/m4bwav/mapwright/wiki/Gallery. Code: https://github.com/m4bwav/mapwright
