# The 10 maps in the r/cartography post, and the command for each

Every map here comes from mapwright (https://github.com/m4bwav/mapwright), using code plus open data. Each section has a short description, then the exact command. Real places use the free Terrain Tiles (SRTM, GMTED, ETOPO1) for elevation and Natural Earth for coasts and lakes. The `--places` CSV files are in the wiki's `gallery/places/` folder.

## 1. Everest and the Khumbu

Real terrain in the night look: hillshade lit from the north-west, with a dark blue height tint and a graticule every quarter degree.

```
mpw.py relief --bbox=86.5,27.6,87.25,28.3 --look night --places everest.csv --title "Everest and the Khumbu" --frame --graticule 0.25 -o real-everest.png
```

## 2. Hawai'i, the Big Island

The relief look: multidirectional hillshade over hypsometric tints, with the sea shaded by depth.

```
mpw.py relief --bbox=-156.15,18.85,-154.75,20.35 --look relief --places hawaii.csv --title "Hawai'i, the Big Island" --frame --graticule 0.5 -o real-hawaii.png
```

## 3. Crater Lake

The contour look: a pale base with contour lines and soft hillshade, which shows the caldera rim and the cinder cone in the lake.

```
mpw.py relief --bbox=-122.25,42.84,-121.96,43.03 --look contour --places crater.csv --title "Crater Lake" --frame --graticule 0.1 -o real-crater.png
```

## 4. The Aegean

The relief look at a regional scale: islands, coasts and bathymetry from the same elevation tiles.

```
mpw.py relief --bbox=21.0,34.7,28.8,41.0 --look relief --places aegean.csv --title "The Aegean" --frame --graticule 2 -o real-aegean.png
```

## 5. Dunmark (invented, topographic)

An invented coast grown from tectonic plates, erosion and rivers, drawn as a topographic sheet with hypsometric tints, hillshade and an elevation key.

```
mpw.py gen world --seed 42 --cells 30000 --style nordic --out topo
mpw.py render topo --style topographic --title Dunmark -o fic-topo.png
```

## 6. Aerial photo with contours

Contour lines drawn over a public-domain USGS aerial photo, so you can read slope against what is on the ground. The lots are invented, not real property lines.

```
mpw.py site --geojson scripts/data/site-sample.geojson -o site-aerial-contours.png --base aerial --contours --imagery usgs --title "Example site" --subtitle "Invented lots" --outlines "invented lots"
```

## 7. A walled city

Streets, lots with roofs, a wall with towers, a river with bridges, and docks, in the fantasy style.

```
mpw.py gen city --seed 9 --bands 7 --sea 1.57 --river 0.4 --out city
mpw.py render city --style fantasy -o fic-city.png
```

## 8. The Elder Coasts

An invented world drawn in the hand-inked fantasy style: drawn mountains, hills, trees and shore ripples, with letters that sit slightly off their baseline the way hand lettering does.

```
mpw.py gen world --seed 11 --cells 30000 --style soft --out elf
mpw.py render elf --style fantasy --title "The Elder Coasts" -o fic-elder-coasts.png
```

## 9. Metro diagram

Five lines drawn on 45-degree angles. Every station label is placed clear of the other labels and of the edge of the canvas.

```
mpw.py gen metro --seed 4 --lines 5 --out metro
mpw.py render metro -o game-metro.png
```

## 10. Geologic block diagram

Folded, faulted layers cut by the land surface, shown as a block with two cut faces. The same run also writes a vertex-coloured 3D mesh.

```
mpw.py gen geology --seed 3 --out geo
# opens as geo/block.svg (also geo/block.obj for a 3D tool)
```
