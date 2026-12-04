# 10 · Geospatial indexing — "near me" at scale

Nearby drivers, restaurants that deliver here, friends on a map, geofenced alerts, surge zones: they all
ask *which things are near this point?* The trick is always the same one. **Turn two dimensions into one
key**, so that "near" becomes a handful of exact-key lookups in a store that already scales. The choices
are about which key, which cell size, and where the index lives.

---

## Four ways to index space

| Scheme | Key | Neighbours | Good for | Limits |
|---|---|---|---|---|
| **Geohash** | a base-32 string; a shared prefix means the same rectangle | 8, at two distances (edge and corner) | prefix range scans in any sorted store (B-tree, Bigtable, Redis sorted sets via `GEOADD`) | rectangles distort with latitude; two points 1 m apart across a cell edge can share no prefix |
| **Quadtree / R-tree** | a tree of bounding boxes | walk the tree | static or slowly changing shapes; PostGIS's GiST index | tree rebalancing on every move; hard to shard; poor for 10⁶ writes/s |
| **S2** (Google) | 64-bit ID along a Hilbert curve on a cube's faces | 4 edge + 4 corner, cells are quadrilaterals | covering arbitrary regions with ranges of IDs; exact hierarchy | squares again: two neighbour distances |
| **H3** (Uber) | 64-bit ID of a hexagon | **6, all at one distance** | movement, density, supply and demand per area; rings that approximate a circle | the hierarchy is only approximate in space; 12 pentagons per resolution |

{: .say }
> "I'll index positions by H3 cell: the cell ID is a 64-bit integer, so the index is just a hash map
> from cell to the set of drivers in it, and a radius query is a fixed number of exact lookups."

## H3, the part an interviewer will probe

Uber built H3 to bucket marketplace events into cells and open-sourced it in 2018. Its post names the
uses: surge pricing measured as supply and demand per hexagon, dispatch, and city-wide analysis. Postal
codes and city zones were rejected because they have unusual shapes and sizes and change for reasons
unrelated to the business.

- **Why hexagons.** A hexagon has one distance between its centre and every neighbour's centre. A square
  has two (edge and corner) and a triangle three. So a ring of hexagons approximates a circle, smoothing
  and gradients need one coefficient instead of several, and something moving through a city is
  quantised evenly whichever way it goes.
- **The grid.** Hexagons are laid on the faces of an icosahedron (a gnomonic projection). A sphere cannot
  be tiled by hexagons alone, so every resolution also has **exactly 12 pentagons**, at the icosahedron's
  vertices. They are mostly at sea; production code still has to tolerate them.
- **The hierarchy.** There are 16 resolutions (0–15). Resolution 0 has 122 base cells (110 hexagons and
  12 pentagons). The aperture is 7: each cell has seven children, each about 1/7 of its area. The children
  **do not tile the parent exactly**, so containment is approximate in space but exact in the IDs.
  Parent and children are a few bit operations on the ID.
- **The ID.** A cell is a 64-bit integer, for example `0x8828308281fffff` (a resolution-8 cell in San
  Francisco). That fits a hash-map key, a Kafka partition key or a SQL `BIGINT` column.
- **The functions you will name.**
  - `latLngToCell(lat, lng, res)`: a point to its cell.
  - `gridDisk(cell, k)`, called `kRing` before H3 v4: the cell plus k rings around it, which is 1, 7, 19
    and 37 cells for k = 0 to 3.
  - `cellToParent` and `cellToChildren`: move between resolutions.
  - `compactCells`: turns a region into the fewest cells across mixed resolutions. Uber's example is
    California: 10,633 cells at resolution 6 become 901.

### Resolutions worth remembering

From the h3geo.org resolution table (averages; real cells vary with position):

| Res | Avg area | Avg edge | Typical use |
|:-:|---:|---:|---|
| 7 | 5.16 km² | 1.41 km | a neighbourhood; city-level heat maps |
| 8 | 0.737 km² | 531 m | **nearby-driver index**, surge zones |
| 9 | 0.105 km² | 201 m | crowded downtown cells, pickup points |
| 10 | 0.015 km² | 76 m | a block; venue geofences |

**The arithmetic that picks a resolution.** The question is how many candidates one ring returns. Take
3,000 drivers in a 2 km radius downtown. That radius covers about 17 resolution-8 cells, so each cell
holds about 180 drivers, and a cell over 300 is worth splitting. In a suburb there might be half a
driver per cell, so the query expands rings until it has enough candidates. One fixed resolution is
wrong in both places. That is why designs **index at one resolution and split hot cells one level
finer**.

## The index itself

```mermaid
flowchart LR
  P[Driver app] -->|every 4 s: lat, lng, seq| G[Gateway]
  G -->|cell = latLngToCell(res 8)| I[(In-memory index per city<br/>driver → cell, position, seq, seen_at<br/>cell → set of drivers)]
  Q[Matcher] -->|gridDisk(pickup, k), k = 1, 2, 3 until 20 drivers| I
```

- **Two maps, both in RAM.** One maps a driver to their cell, position, sequence number and last-seen
  time. The other maps a cell to the set of drivers in it. A move is one overwrite plus, when the
  cell changes, a remove and an add.
- **Overwrite-only and lossy is fine.** Positions go stale in seconds, so do not replicate them
  synchronously or write them ahead to disk. After a crash, the next report (4 s later) refills the
  index. Keep history on a log *off* the hot path.
- **Sequence numbers, not arrival order.** Phones buffer fixes in tunnels and flush them late. Accept
  a fix only if its sequence number is higher than the stored one, or an old packet moves the car
  backwards.
- **Expiry.** A driver silent for N seconds leaves the index. "Not reporting" must not look like
  "available".
- **Shard by city** (or by a coarse parent cell). Queries never cross a city, so a shard is a failure
  domain that matches the product.
- **Shortlist by distance, decide by road ETA.** Cells find *candidates*. A river or a one-way grid
  makes straight-line distance a bad ranking, so a routing service ranks the shortlist.

## When you do not need any of this

Below roughly 10⁴ moving objects, one PostgreSQL with PostGIS does the job. Use a GiST index on a
`geography` column, `ST_DWithin` for the radius and `ORDER BY location <-> point` for nearest-first.
Add `SELECT … FOR UPDATE SKIP LOCKED` to claim a row. Name the crossover number, and the in-memory
cell index becomes an evolution rather than a starting point.

## Traps

- **"Use a geohash" as the whole answer.** That names a key but not the boundary problem, the density
  problem or what happens on a crash.
- **Querying only the pickup's cell.** The nearest driver is often in the next cell, so always include
  ring 1.
- **One resolution everywhere.** It is too coarse downtown and too fine in a suburb.
- **Treating cell distance as travel time.** 200 m across a river can be a 12-minute drive.
- **Persisting every position synchronously.** 10⁶ writes/s to protect data that is stale in 4 s.
- **Forgetting the 12 pentagons** when a library call assumes six neighbours.

**Sources.** Uber Engineering, *H3: Uber's Hexagonal Hierarchical Spatial Index* (2018); h3geo.org
documentation (*Indexing*, *Tables of cell statistics across resolutions*). **Decisive in:**
[SD-39 Nearby drivers & ride matching](../solutions/SD-39-ride-matching/SD-39_Ride_Matching_Reference_Design.md).
