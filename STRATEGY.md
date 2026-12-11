# Strategy

Exact Kruskal, tuned for constant factors in pure-stdlib Python 3.13.
The hidden tests hold at most 50,000 vertices and 100,000 edges, so at
this size parsing and sorting dominate; the algorithm choice is the
plain one and the work goes into making each stage run in C where
possible.

## Parsing (the hot spot)

The input format is guaranteed: plain decimal integers separated by a
single space, LF line endings, no sign, no leading zeros. So the raw
bytes are translated (separators to commas, one C pass) into a JSON
integer list and parsed by the standard library's C JSON scanner
(`_json.make_scanner`, the accelerator behind `json.loads`). This
avoids splitting the file into ~300k byte tokens and converting each
one from Python, and avoids importing the full `json` package (which
pulls in `re` and costs more startup than it saves on the smaller
tests). A `map(int, data.split())` fallback covers a Python build
without the C scanner. Locally this parse measured roughly 2-3x faster
than `map(int, data.split())` on dense/large-weight shapes and faster
on every shape tested.

## Edges as packed integers

Each edge becomes one int, `(w << 32) | (u << 16) | v`
(`n <= 50000 < 2**16`, `w < 2**62`). One built-in `list.sort()` of
plain ints then orders edges by weight; ties break by endpoints, which
does not affect the MST total. Sorting packed ints measured several
times faster than sorting `(w, u, v)` tuples (tuple comparison and
allocation), and unpacking in the scan is two shifts and a mask, with
the weight recovered by `e >> 32` only for accepted edges.

## Union-find scan

Union by size, iterative find with path halving, everything inlined in
one loop over local variables. Two cheap rejections run before any
find walk:

- If both endpoints already hang off the same direct parent
  (`parent[u] == parent[v]`, which also covers loops `u == v`), they
  are in the same component and the edge is skipped immediately. Most
  rejected edges on the dense / repeated-weight / star shapes die here
  without a find walk.
- The scan breaks as soon as `n - 1` edges are taken, so shapes whose
  tree edges are the lightest (chain, star, zeros-and-giants) never
  touch the heavy tail of the sorted list.

Two edge-count shortcuts run before/instead of the sort: `m < n - 1`
cannot span `n` vertices, so it answers -1 without packing or
sorting; `m == n - 1` admits at most one spanning tree, so the scan
runs unsorted — acyclic edges are that tree and their sum is the MST
weight, while any cycle or loop leaves `taken < n - 1` and answers
-1. The find walks use single-lookup path halving (parent and
grandparent fetched once per step instead of re-indexing
`parent[parent[ru]]`).

Disconnected graphs are otherwise detected by exhaustion
(`taken < n - 1` after the full scan) and answer -1; `n == 1`
answers 0. Weights and the
total are exact Python integers end to end — no float anywhere — so
answers past 2**63 and weights in the 2**53..2**54 band stay exact.

## What was measured and rejected

- `(w, u, v)` tuple edges: sort several times slower than packed ints.
- Keeping weights as bytes and sorting by (length, lexicographic):
  the extra stable sort pass with a Python key function cost more than
  the big-int conversions it saved.
- `heapq.nsmallest` / heapify-and-pop for the dense shape: the dense
  test's isolated-heavy vertex forces Kruskal to examine almost every
  edge before connecting, so partial selection saves nothing and
  per-pop Python calls cost more than one C sort.
- Boruvka / Prim with a heap: more Python-level work per edge at these
  sizes than one sort plus a linear scan.
