# W3, W4 and W7 scope: analyse an imported map

Problem: the climate, current and town commands run on an import, but nobody measured whether the answers hold, and every import was taken to be 1000 km across.

## Shape

- No new command. `import --km WIDTH` states the real width; a georeference in degrees, `--units m` or an Azgaar save gives it.
- `km_per_unit` in the recipe and `kmu` in mesh.json carry it. Travel, town count and spacing, slopes, climate distances, the scale bar and export ground size read it. Child maps inherit it. A map without a known size writes neither, so earlier folders rebuild unchanged.
- Coordinates in features.geojson stay 1000 per map unit; the recipe states what a unit is.
- `gen realms` draws the true coast. Recipes from before 1.8 keep the old picture so their check passes.

## Bars (at 6000 cells, from TESTS.md T-20261221-4)

Koppen group 85 %, class 72 %, currents 85 %, old cities and towns 90 %, new towns on an old site 50 %, for maps that hold heights.

## Limits

- Without heights the Koppen group agrees on 53 to 68 percent. W6 is meant to raise that.
- Currents are rules by coast and latitude, with no gyres. A circulation model stays out of scope.
- Realm borders on an import were not compared with the original.
