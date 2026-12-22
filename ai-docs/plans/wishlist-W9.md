# W9 scope: a whole map in another projection

Problem: `project` moves one point. A finished map picture or vector file could not be moved to another projection, and free converters blur the picture.

## Shape

- `project MAP -o OUT --from A --to B`. MAP is a picture, or a GeoJSON, KML, GPX or shapefile. A and B are names from `project --list` with settings: `eqdc:lon0=15,lat0=50,lat1=40,lat2=60`.
- New projection: equidistant conic (`eqdc`). Settings left out are chosen from the area the map covers, and printed.
- Where the picture lies: `--bounds W,S,E,N`, `--gcp px,py,lon,lat`, a world file, or the whole world.
- `--center LON,LAT` recentres. `--back` undoes a run from the notes written beside its output.

## Picture size and loss

- An output pixel is one step. The output is made so large that no step moves more than one source pixel along either axis. Then every source pixel is the nearest one to some output pixel.
- With `--sample nearest` the way back is exact, pixel for pixel. `--sample smooth` (cubic) looks better and costs a small error, which is measured and printed.
- Some projections squeeze a pole into a point. No size is enough there. The size then follows 90 percent of the source pixels, and the command says how many are not kept.

## Bars

- Points: there and back within 1e-9 degrees. Equidistant conic against Snyder's worked example.
- Vector files: every vertex is moved by the formula alone, and comes back within 1e-9 degrees.
- Pictures: with `nearest` and a size that keeps every pixel, the picture that comes back equals the source.

## Limits

- Sphere only, as in the rest of `project`.
- Pictures are 8 bits per channel. A 16-bit heightmap is refused, not rounded.
- `lat0` recentres azimuthal and conic projections. The others recentre by longitude.
