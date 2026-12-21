# Reddit showcase drafts (2026-12-06)

Request: 10 to 20 good-looking maps (half real, half invented: Tolkien-like, sci-fi, others) for Reddit, the wiki and the README, plus a short post to be rewritten before posting.

Done: 0.42.0 added `mpw.py relief` (real places from Terrain Tiles). Images and the command for each: wiki [Gallery](https://github.com/m4bwav/mapwright/wiki/Gallery) (`gallery/*.jpg` in the wiki repo, place CSVs in `gallery/places/`). README has an 8-image strip.

Round 2 (0.43.0, same day): every map kind got a showpiece look (PRs #105 to #109) and the gallery was rebuilt: 13 real places (framed, with Natural Earth rivers and a graticule) and 21 invented maps. Build script: D:/tmp scratch, not kept; the commands are on the Gallery page.

Best 20 for a Reddit gallery: real Alps, South Island, Everest, Aegean, Hawai'i, Grand Canyon, Scotland, Crater Lake; invented Elder Coasts (fantasy), Elder region, Broken Marches, city, old-school dungeon, vellum dungeon, lava cave, battle with road, swamp battle, subsector, system chart, ocean globe.

Round 1 notes: left out on purpose (looked weak): to-scale star system (mostly empty), lava and solution caves (thin single passages), battle map. Candidates for a later pass.

## Before posting

- Read each subreddit's rules on AI and self-promotion first. r/mapmaking and the Cartographers' Guild are often hostile to AI. These maps are procedural code, not image models (the optional `aistyle` pass was not used), so say that plainly.
- Reddit galleries take up to 20 images. Lead with the strongest: Alps, South Island, Everest night, Elder Coasts, Qaddar Isles, star sector.

## Draft: r/worldbuilding or r/proceduralgeneration (invented maps)

Title: I built a free map generator that grows worlds from plates and erosion, then zooms into regions, cities, dungeons and star sectors

Body:
Every map here comes from one command, with no painting afterwards and no AI image model. Worlds start as tectonic plates, get eroded, then get rivers, lakes, a climate model and biomes. Names come from a sound pattern you can change (soft, harsh, nordic, desert and so on).

Same seed, same map. You can zoom a world into a region and keep the coastline, or drop a city on one of its towns.

There's a hand-drawn fantasy look with little mountains and forests, old-school blue and black-and-white dungeons, caves with lava glow, battle maps with trees, ruins and torchlight, and sci-fi star sectors, system charts, deck plans and lit planet globes. It exports to Unity, Unreal and Godot heightmaps, Tiled and Universal VTT.

It's open source (MIT), Python with no installs. It's built as a skill for AI coding agents, but the script runs fine on its own.

Gallery with the command for every image: https://github.com/m4bwav/mapwright/wiki/Gallery
Code: https://github.com/m4bwav/mapwright

Happy to hear what looks off. Coastlines and label placement are where I'd like the most criticism.

## Draft: r/MapPorn or r/gis (real places)

Title: Shaded relief of the Alps, Everest, New Zealand and 10 other places, drawn from free open elevation data

Body:
I added real places to a map tool I've been building. It pulls free elevation tiles (Terrain Tiles on AWS Open Data, built from SRTM, GMTED, ETOPO1), lights them from three directions, tints by height, adds Natural Earth rivers, lakes and coasts, and sets labels, a graticule, a scale bar and the credit line.

Six looks: relief, desert, swiss (pale), contour, antique and night. One command each, and the bounding box and place list for every map are on the gallery page.

It's Web Mercator, so the scale bar is only true at the centre latitude. That's fine at this size, but I know some of you will ask.

Gallery and commands: https://github.com/m4bwav/mapwright/wiki/Gallery

## Short comment version

Made with mapwright, a free open source map tool (Python, no installs). Not an AI image: the terrain is real elevation data or seeded procedural generation, and every map has its exact command on the gallery page: https://github.com/m4bwav/mapwright/wiki/Gallery
