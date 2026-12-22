# Reddit post for mapwright (2026-12-06)

Target: r/proceduralgeneration (generator-first audience, gallery posts welcome, open-source tools fine).
Skip r/mapmaking and r/worldbuilding for launch: hand-drawn culture and strict self-promo rules.

Format: image gallery, 6 images, repo link in the first comment.
Order: fic-elder-coasts, fic-battle-road, a city or dungeon from the wiki gallery, fic-sector, fic-ocean-globe, real-alps.
Images: https://github.com/m4bwav/mapwright/wiki/Gallery

Title: I built a world generator in plain Python (stdlib only): plates, erosion, rivers, biomes, towns, roads, and child maps that keep the parent's coastline

Body:
Every map here came from one command, no image models involved. Worlds start from tectonic plates, erode, drain into rivers and lakes, get climate and biomes, then settlements ranked by site and roads laid by least-cost paths. Zooming in makes a child map that keeps the parent's coast, rivers, towns and names.

The same tool does cities, dungeons (cyclic lock-and-key, caves, BSP), battle maps that export to Foundry, star sectors and planet textures without seams. A `check` command runs proof bars on each world (rivers flow downhill, rain shadows sit on the lee side, routes are connected).

Image 6 is a real place: hillshaded relief from open elevation data.

Free and open source, MIT. Happy to talk about the erosion or the naming system. Link in the comments.

First comment: Repo and full gallery with the command for each map: https://github.com/m4bwav/mapwright

## Commands for the 6 images (from the wiki Gallery, already listed there)
1. gen world --seed 11 --cells 30000 --style soft --out elf; render elf --style fantasy --title "The Elder Coasts" -o fic-elder-coasts.png
2. gen battle --seed 7 --road --out road; render road -o fic-battle-road.png
3. gen city --seed 9 --bands 7 --sea 1.57 --river 0.4 --out city; render city --style fantasy -o fic-city.png
4. gen sector --seed 12 --out sub; render sub -o fic-sector.png
5. gen planet --seed 6 --kind ocean --clouds --out pl; render pl --view globe -o fic-ocean-globe.png
6. relief --bbox=5.9,45.0,8.4,46.95 --look relief --places alps.csv --title "The Western Alps" --frame --graticule 1 -o real-alps.png (alps.csv in wiki gallery/places)
