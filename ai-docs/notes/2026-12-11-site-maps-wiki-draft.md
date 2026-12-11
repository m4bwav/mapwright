# Site maps on the wiki: drafts and checklist (2026-12-11)

Mark's request: a gallery section on the kinds of real estate map mapwright can make, and a section elsewhere on how to make them.

Done in the repository (1.1.0 pull request): [references/site-maps.md](../../references/site-maps.md) is the how-to, the README has a "Site maps for land and real estate" section, and `site --views all` makes the three sheets in one run.

Not done: the pictures and the wiki pages. The session that wrote this could not reach the imagery or elevation servers, and the wiki is its own repository. The drafts below are ready to paste once the pictures exist.

## Rules for the pictures

- Invented lots only: `scripts/data/site-sample.geojson`. Never a real listing, a real owner's lot lines or a site anyone is looking at.
- Public-domain imagery for anything published: `--imagery usgs`. Esri tiles stay out of the wiki and the README (AGENTS.md: no scraped commercial tiles). USGS imagery stops at zoom 16, so keep the frame a few hundred metres across or wider and accept a soft photo.
- Look at each sheet before it goes up. If the invented lots sit on a road, a building or water, or the ground is so flat that no contour crosses them, move the lots in the sample file, rerun the tests and draw again.
- Same export as the rest of the gallery: PNG at `MAPWRIGHT_PNG_SCALE=2`, saved as JPEG under `gallery/` in the wiki repository.

## Commands and file names

```
mpw.py site --geojson scripts/data/site-sample.geojson -o site.png --views all --imagery usgs --title "Example site" --subtitle "Invented lots"
mpw.py site --geojson site-colours.geojson -o site-assemblage.png --base aerial --imagery usgs --title "Assemblage" --subtitle "Invented lots, a colour per owner"
mpw.py site --geojson scripts/data/site-sample.geojson -o site-neighbourhood.png --base aerial --imagery usgs --bbox=W,S,E,N --title "Neighbourhood"
mpw.py relief --bbox=W,S,E,N --look relief --places site-places.csv --title "Setting" -o site-setting.png
```

- `site-aerial.jpg`, `site-topo.jpg`, `site-aerial-contours.jpg`: from the first command.
- `site-assemblage.jpg`: the sample with a `color` on each of the three lots (`#ffd400`, `#00c2ff`, `#ff5fa2`), saved as `site-colours.geojson` beside the place CSVs in the wiki repository.
- `site-neighbourhood.jpg`: a frame about three times as wide as the default one. Fill in W,S,E,N.
- `site-setting.jpg`: a frame about 10 miles across around the lots, with three to five town or landmark names in `site-places.csv`.

## Draft: Gallery page section

Place it after "Real places" and before "Invented worlds". Update the intro's version and map count.

```
## Site maps for land and real estate

Outlines over an aerial photo or a topographic sheet, at lot scale. The lots here are invented; they are not real property lines. How to make your own: [Site maps](Site-Maps).

### Aerial

![Aerial site map](https://github.com/m4bwav/mapwright/wiki/gallery/site-aerial.jpg)

What is on the ground now. One run with `--views all` made this sheet and the next two on the same frame.

    mpw.py site --geojson scripts/data/site-sample.geojson -o site.png --views all --imagery usgs --title "Example site" --subtitle "Invented lots"

### Topo

![Topographic site map](https://github.com/m4bwav/mapwright/wiki/gallery/site-topo.jpg)

Elevation tint, hillshade, contours labelled in feet and an elevation key.

### Aerial with contours

![Aerial site map with contours](https://github.com/m4bwav/mapwright/wiki/gallery/site-aerial-contours.jpg)

The photo with the contour lines on it: slope read against what is on the ground.

### Assemblage

![Assemblage map](https://github.com/m4bwav/mapwright/wiki/gallery/site-assemblage.jpg)

Several lots, a colour each, from a `color` property on every feature.

    mpw.py site --geojson site-colours.geojson -o site-assemblage.png --base aerial --imagery usgs --title "Assemblage" --subtitle "Invented lots, a colour per owner"

### Neighbourhood

![Neighbourhood map](https://github.com/m4bwav/mapwright/wiki/gallery/site-neighbourhood.jpg)

The same lots in a wider frame, neighbours in thin lines.

    mpw.py site --geojson scripts/data/site-sample.geojson -o site-neighbourhood.png --base aerial --imagery usgs --bbox=W,S,E,N --title "Neighbourhood"

### Setting

![Setting map](https://github.com/m4bwav/mapwright/wiki/gallery/site-setting.jpg)

Where the site sits: shaded relief of the wider area with named places.

    mpw.py relief --bbox=W,S,E,N --look relief --places site-places.csv --title "Setting" -o site-setting.png
```

## Draft: Site-Maps wiki page

A wiki copy of [references/site-maps.md](../../references/site-maps.md): same sections, `mpw.py` written out in place of `MPW`, the three pictures from the gallery at the top, links to the Gallery section and to Commands. Add "Site maps" to `_Sidebar` under the real-place pages and to the Home page list.

## Draft: README strip

Once the pictures are on the wiki, add a third row to the README gallery strip with `site-aerial.jpg`, `site-topo.jpg`, `site-aerial-contours.jpg` and `site-assemblage.jpg`, and change "All 34 maps" to the new count.

## Checklist

All five done 2026-12-11 on Windows: sample kept where it was, pictures and pages live on the wiki, README row added. Frames: neighbourhood -105.2181,39.7726,-105.1979,39.7886; setting -105.302,39.708,-105.114,39.853.


1. Draw the first command with real tiles. Look at all three sheets.
2. Move the sample lots if needed; rerun `python -m unittest discover -s tests`.
3. Draw the other three pictures; fill in the frames above.
4. Wiki repository: pictures under `gallery/`, the Gallery section, the Site-Maps page, sidebar and Home. Run the wiki verify script.
5. README strip row and count.
