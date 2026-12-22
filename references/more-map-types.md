# More map types: research and what was built

Loaded on demand from skills/mapwright/SKILL.md. Code: `scripts/mpw_more.py`. CLI: [cli-generate.md](cli-generate.md).

Added in 1.3.0 (2026-12-13). Five of these were already researched in [game-map-generation.md](game-map-generation.md) but never built (node maps, Isaac floors, Spelunky paths, wave function collapse, Age of Empires style skirmish maps). Three fill gaps no file covered: metro diagrams, mazes and political realms. Measured numbers below are over seeds 1 to 50 at default settings unless marked.

## 1. Run node map (`gen nodemap`)

Source: [game-map-generation.md section 4.1](game-map-generation.md#41-slay-the-spire) (a community write-up of Slay the Spire's rules; not a developer source).

- Grid `--width` 7 by `--floors` 15. `--paths` 6 walks start on random columns (the first two on different ones) and step to one of the 3 nearest columns above, never crossing an earlier edge. Straight up never crosses, so a step always exists.
- Fixed floors: first all monsters, floor 9 of 15 (scaled as floors x 8 / 15) all treasure, top all rest sites, then one boss.
- Other nodes roll monster 45, elite 16, event 22, rest 12, shop 5 (`--easy`: 53 and 8). Rules: no elite or rest on the first five floors, no rest just below the top, elite, shop and rest never follow themselves, exits of one node are different types. A node with no legal type restarts the typing; measured mean 0.02 restarts, max 1.
- Bars: every node on a start-to-boss path, no crossing edges, the rules, and the fairness numbers (distinct paths, min and max elites and rests along any path). About 59 nodes per map.

## 2. Room-grid floor (`gen roomgrid`)

Source: [game-map-generation.md section 2.4](game-map-generation.md#24-the-binding-of-isaac-rooms-grown-on-a-grid) (Boris the Brave's reading of The Binding of Isaac).

- 9 by 8 grid, start in the middle, room count `random(0..1) + 5 + level x 2.6`. Queue growth, refusing a neighbour that already touches more than one room, a 50 percent roll, or the count reached.
- Boss on the farthest dead end; restart when the count is wrong, there are fewer than 3 dead ends, or the boss touches the start (mean 0.54 restarts, max 3). Treasure and shop on other dead ends.
- Secret room: an empty cell touching 3 rooms and no dead end; the rule loosens to 2, then 1, then allows dead ends, so it always places. The tier is stored.
- Bars: all rooms reached, boss rules, specials on dead ends, secret tier.

## 3. Side-view platformer level (`gen platformer`)

Source: [game-map-generation.md section 2.1](game-map-generation.md#21-spelunky-4x4-rooms-with-a-guaranteed-path) (Darius Kazemi on Spelunky Classic). Room templates are our own, not the game's.

- 4 by 4 rooms of 10 x 8 tiles. The solution path rolls 1 to 5: left, right or down; a side wall drops it and reverses. Dropping out of the bottom row ends it.
- Path rooms get a two-tile corridor on a solid floor, a floor hole where the path drops out (type 2) and a ceiling opening where it lands (type 3), plus one-tile steps and treasure by chance. Off-path rooms are random fill with no promise (type 0).
- Bar: the exit is reached by a mover that walks, jumps one tile up and over, and falls. Plus the room-type rules. Passed 40 of 40 seeds in tests.

## 4. Wave function collapse tile map (`gen wfc`)

Source: [game-map-generation.md section 8](game-map-generation.md#8-wave-function-collapse-and-constraint-solving-in-shipped-games) and [cities-and-dungeons.md section 5.4](cities-and-dungeons.md#54-wave-function-collapse).

- Simple tiled model: eight terrains in a chain (deep, water, sand, grass, forest, hill, mountain, snow), each allowed next to itself and its chain neighbours. Lowest-entropy cell first, weighted collapse, arc-consistency propagation, restart on contradiction (count stored as the method's cost).
- Plain WFC on these rules gives speckled noise (it only sees neighbours). `--clump 6` multiplies a tile's weight by 1 + clump x settled neighbours of that tile; rules stay exact, patches grow. `--clump 0` is plain WFC.
- `--island` is partial pre-fill (the extension the PCG via machine learning book names): deep water border and a grass core a third of the map across. Without the core the border's water out-competed land (2 percent land); with it about 16 percent at 64 x 40.
- `--share N` gives each map its own character (since the 2026-12-14 harvest of a planet generator's notes on r/proceduralgeneration, https://www.reddit.com/r/proceduralgeneration/comments/1yhf9c0/trying_to_add_more_variance_to_my_planet_generator/ : the maker spreads biomes on a planet grid with a barebones WFC, pre-collapses some tiles weighted by a random per-landscape share, then runs the solver for the rest). Here: draw one uniform share per terrain and normalise it (the map's mix, written to tiles.json as `mix`), pre-collapse N random open cells to tiles drawn from that mix among those each cell still allows, and multiply the solver's weights by the mix. Rules stay exact. Measured with `--clump 6`, seeds 1-30 at 48 x 32: without it 23 of 30 maps had one terrain over half the map (mean 2.8 terrains at 5 percent or more); N = 32 cut that to 7 of 30 (5.0 terrains), N = 64 to 3 of 30 (5.4). Held out, seeds 501-530 at 64 x 40 with N = 106: 27 of 30 to 3 of 30, terrains at 5 percent or more 2.7 to 5.7, dominant terrains seen 5 to 8 of 8. Maps still differ (mean pairwise total-variation distance of the terrain mix 0.384, against 0.545 for the runaway maps and 0.346 for `--clump 0` on seeds 1-10). The result follows the drawn mix loosely (total variation 0.296 on the held-out seeds), since clumping still grows patches. Use about one cell in 24; 0 is off and leaves earlier maps byte-identical.
- Bars: every neighbour pair allowed, pre-fill kept, restarts. With `--share`, the drawn mix is recorded (one share per terrain, summing to 1) and the largest terrain and its distance from the mix are reported. No connectivity promise; that is the method's known limit.

## 5. Fair skirmish map (`gen skirmish`)

Source: [game-map-generation.md section 7.2](game-map-generation.md#72-age-of-empires-ii-random-map-scripts) (Age of Empires II script order: players, land, terrain, connections, objects).

- Terrain from two smoothed value-noise fields, sampled at each cell's canonical twin so the map is exactly symmetric: 180-degree rotation for 2 players, 90 degrees for 4.
- Player 0's resources go in distance rings (food 4-6, gold 7-10 twice, stone 8-11, wood grove 9-13 tiles) and are copied by the symmetry. Connections: A* from player 0 to every other start and to each own resource (open 1, forest 4, rock 12, water 20), carved and copied.
- Bars: symmetry of terrain and resources, all starts joined, each player's walk to each resource kind equal, resources in their rings and dry. An A* bug (heuristic compared to path cost) sealed a start or resource in 10 of 40 seeds in the first build; fixed, 120 of 120 pass.

## 6. Octilinear metro diagram (`gen metro`)

Sources (verified 2026-12-13): Harry Beck drew his London Underground diagram in 1931; it was trialled in 1932 and first issued as a pocket map in January 1933 ([TfL](https://tfl.gov.uk/corporate/about-tfl/culture-and-heritage/art-and-design/harry-becks-tube-map), [London Transport Museum](https://ltmuseum.co.uk/collections/stories/design/transforming-tube-map-harry-becks-iconic-design)). It set the style of straight lines at 0, 45 and 90 degrees with even station spacing. Nöllenburg and Wolff, "Drawing and Labeling High-Quality Metro Maps by Mixed-Integer Programming", IEEE TVCG 17(5):626-641, 2011, doi:10.1109/TVCG.2010.81 ([author PDF](https://i11www.iti.kit.edu/extra/publications/nw-dlhqm-10.pdf)), treat layout and labelling as one problem, each NP-hard alone; hard rules (octilinear edges, kept neighbour order, no crossings) and soft ones (few bends, straight lines through stations, even edge lengths). The rule lists are our summary of that paper, not quoted.

- Lines start on the edge aimed at the centre and walk a grid one step at a time, turning only by 45 degrees after at least 3 straight steps. A line stops before reusing a node of its own, sharing track, or crossing a diagonal of another line between nodes.
- Lines must join through shared nodes into one network, else the set is redrawn (mean 0.32 redraws, max 2). Stations: termini, every interchange, and stops every 2 to 4 steps with no two stations side by side. Names from `names`.
- Labels (1.4): a greedy placer, not the paper's integer program. Busiest stations first; 8 spots around each station at 6 to 48 px out and font sizes 10 down to 6; a spot must stay on the canvas and clear every placed label and every station dot, and among those the one crossing fewest track segments wins. Over 120 maps (seeds 1 to 40 at 5 lines/grid 40, 8/60 and 8/30; 9837 stations): 0 label overlaps, 0 off canvas, 0 unplaced, 2 labels touching track. Text width is estimated at 0.6 em per character. About 0.06 s per map.
- Bars: labels clear of each other and the edge with every station named, octilinear segments, no bend over 45 degrees, crossings only at stations and no shared track, network connected, interchanges and termini are stations. Mean 7.6 interchanges with 5 lines.

## 7. Maze (`gen maze`)

Sources (verified 2026-12-13): Jamis Buck, Mazes for Programmers (Pragmatic Bookshelf, July 2015) for the algorithms, their biases and braiding; its "Braiding Mazes" section defines a braid maze as one with no dead ends and controls braiding by dead-end culling ([O'Reilly preview](https://www.oreilly.com/library/view/mazes-for-programmers/9781680501315/f_0066.html)). David Bruce Wilson, "Generating random spanning trees more quickly than the cover time", STOC 1996 ([PDF](https://sites.math.rutgers.edu/~zeilberg/akherim/WilsonSpanningTree.pdf)): loop-erased random walks give a uniform spanning tree in expected time tied to the mean hitting time.

- `--algo backtracker` (long winding passages), `wilson` (unbiased), `prim` (many short dead ends), `kruskal`. `--braid F` opens that share of dead ends into loops, joining two dead ends where it can.
- Measured dead-end share at 24 x 16: backtracker 10.6 percent, wilson 29.0, kruskal 30.1, prim 31.8. Mean solution length (entrance top left, exit bottom right): 112, 61, 58, 44 steps.
- Bars: every cell reached, passages only between side neighbours, perfect (cells minus one passages) when braid is 0, solution valid.

## 8. Political realms on a world (`gen realms`)

An imported map that names its realms and draws no borders grows them from the names (1.28.0, [importing maps](importing-maps.md)).

Source (verified 2026-12-13, corrected): Azgaar's Fantasy Map Generator ([repo](https://github.com/Azgaar/Fantasy-Map-Generator), [wiki](https://github.com/Azgaar/Fantasy-Map-Generator/wiki)) grows cultures and states over a cost surface rather than by straight-line distance. States start from a capital burg and expand through a priority queue; cost depends on biome (tundra, glacier and taiga dear, native biome cheap), culture match and expansionism, which divides the cost. Our rule takes only the idea (multi-source cheapest-cost growth from capitals); the memory version said "terrain, rivers", and the river penalty here is our own choice, not FMG's.

- Capitals: cities first, then towns by score, at least 6 cell spacings apart, up to `--count`. Multi-source Dijkstra over 8 neighbours of land cells; step cost grows with height change and high ground, entering a river adds 3 spacings, each realm has a seeded reach of 0.85 to 1.15 so borders are not plain bisectors.
- A shortest-path tree keeps each realm in one piece. Islands with no capital stay unclaimed and are counted.
- Capitals: the best town sites on a generated world; on an imported map its marked capitals, then its largest towns (1.20.0). `--capitals "First;Second"` names them. An imported map that came with borders keeps them, unless `--count` or `--capitals` asks for grown ones.
- Bars: capital inside its realm, realms contiguous, all land reachable from a capital claimed, no sea claimed. The folder stores its parent's path relative to itself, as `gen region` does.

## 9. Metroidvania world map (`gen metroidvania`)

Sources (verified 2026-12-13): Joris Dormans, "Adventures in Level Design: Generating Missions and Spaces for Action Adventure Games", PCG Workshop 2010, doi:10.1145/1814256.1814257 ([PDF](https://www.pcgworkshop.com/archive/dormans2010adventures.pdf)): generate the mission (what to do, in what order: locks and keys) apart from the space, with graph grammars. Boris the Brave, "Dungeon Generation in Unexplored" (2021, [post](https://www.boristhebrave.com/2021/04/10/dungeon-generation-in-unexplored/)) on lock-and-key cycles in Dormans' game. Background: [game-map-generation.md section 3](game-map-generation.md#3-graph-first-generation-and-grammars).

- Not a grammar: staged growth, which gives the same guarantee more simply. Rooms sit on a `--cols` x `--rows` grid, about 62 percent filled. Zone 0 grows from the start on the left edge; ability k (dash, double jump, swim, grapple, bomb or key, `--abilities` 2 to 6 of them in seeded order) lies at the far end of zone k; one door needing ability k leads into zone k+1, which grows only from its own rooms. The boss sits at the far end of the last zone.
- `--loops` (default 0.4) adds doors between neighbouring rooms: into a later zone always gated by that zone's own ability (an earlier gate would make an ability optional), within a zone open, a shortcut behind an earlier ability, or a one-way drop.
- Bars: doors only between side neighbours and naming real abilities; completable (a walk from the start that picks up every reachable ability and repeats reaches every room, every ability and the boss); no softlock (from every room, with the abilities held on first arriving, the start can be reached again, one-way drops honoured); every ability gates something (without it some room is out of reach); one ability per room, none at the start. Over 450 maps (seeds 1 to 150 at defaults, 6 abilities on 14 x 9, 2 abilities on 6 x 4 with every loop): all bars pass; 87 regrowths in all.
- map.svg: rooms coloured by area, gated doors in the ability's colour with its letter, ability pickups as lettered circles, S start, X boss, triangles for one-way drops, and a legend of gate types with where each ability is found and which area it opens.

## Not built (candidates for later)

Transit with real geography (octilinear layout of a real network) and treasure maps with a pictorial route.
