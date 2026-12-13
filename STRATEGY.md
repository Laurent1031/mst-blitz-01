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
tests). The trailing separator becomes a comma, so a dummy `0` is
appended to complete the list; it lands beyond the first `m` entries
of the edge slices below and is never indexed. A
`map(int, data.split())` fallback covers a Python build without the
C scanner. Locally this parse measured roughly 2-3x faster than
`map(int, data.split())` on dense/large-weight shapes and faster on
every shape tested.

## Edges as parallel lists, sorted by index

The parsed integers are cut into three parallel lists with strided
slices — `us = nums[2::3]`, `vs = nums[3::3]`, `ws = nums[4::3]` —
which are C-level copies, and the edge indices are ordered with
`idx = list(range(m)); idx.sort(key=ws.__getitem__)`. The key
decoration and the sort both run in C, comparing the weights
directly; ties keep input order (the sort is stable), which does not
affect the MST total. The scan then reads `us[i]` / `vs[i]` / `ws[i]`
for each index `i` in order.

This replaced packing every edge into one ~94-bit integer
(`(w << 32) | (u << 16) | v`) and sorting those. Packed ints did sort
several times faster than `(w, u, v)` tuples, but building them cost
a Python-level list comprehension over all edges, and sorting
~94-bit integers compares wider values than the weights alone. The
parallel-list version removes the packing pass entirely and lets the
sort compare plain weights.

## Union-find scan

Min-label union, iterative find with path halving, everything inlined
in one loop over local variables. Unions attach the larger root
label under the smaller, so a component's root is always its minimum
vertex label and the union step needs no size/rank array lookups at
all — one comparison of the two roots decides the direction. Two
cheap rejections run before any find walk:

- If both endpoints already hang off the same direct parent
  (`parent[us[i]] == parent[vs[i]]`, which also covers loops
  `u == v`), they are in the same component and the edge is skipped
  immediately. Most rejected edges on the dense / repeated-weight /
  star shapes die here without a find walk.
- The scan breaks as soon as `n - 1` edges are taken, so shapes whose
  tree edges are the lightest (chain, star, zeros-and-giants) never
  touch the heavy tail of the sorted list.

Two edge-count shortcuts run before/instead of the sort: `m < n - 1`
cannot span `n` vertices, so it answers -1 without slicing or
sorting; `m == n - 1` admits at most one spanning tree, so the scan
runs unsorted — acyclic edges are that tree and their sum is the MST
weight, while any cycle or loop leaves the scan short of `n - 1`
taken edges and answers -1.

Disconnected graphs are otherwise detected by exhaustion (the scan
ends with fewer than `n - 1` edges taken) and answer -1; `n == 1`
answers 0. Weights and the total are exact Python integers end to
end — no float anywhere — so answers past 2**63 and weights in the
2**53..2**54 band stay exact.

### The min-label trade-off

Union by size/rank guarantees O(log n) tree depth; min-label union
gives no such guarantee — adversarial label/weight order could in
principle chain components into a deep tree, and only path halving
keeps repeated finds cheap. What it buys is a leaner hot loop: no
size array to allocate, index, compare, and update on every union.
On the test shapes, whose label and weight order is effectively
random, the trees stay shallow (maximum depth 15 measured locally,
on the long-chain shape) and halving compresses what depth there is,
so the guarantee is traded for constant-factor speed where it does
not bind. A rank-based variant was measured as the conservative
fallback: it still beats the previous packed-int version by 18.7%
locally (versus 21.6% for min-label), so if depth ever became a
concern, restoring the log-depth guarantee would cost only part of
the gain.

## Measured results

Local A/B against the previous packed-int version, over the eight
RULES shapes: 669.1 ms -> 524.6 ms in-process (-21.6%), and
942 ms -> 813 ms as a subprocess including interpreter startup
(-13.7%). Correctness checks on the new version: official examples
7/7, hand-built reference comparisons 8/8, boundary cases plus
randomized fuzzing against a reference implementation 70/70.

## What was measured and rejected

- Packed-integer edges `(w << 32) | (u << 16) | v` (the previous
  version): the Python-level packing comprehension over all edges
  plus sorting ~94-bit ints cost more than strided slicing plus an
  index sort keyed on the weights; superseded as measured above.
- `(w, u, v)` tuple edges: sort several times slower than packed
  ints, let alone the index sort.
- Keeping weights as bytes and sorting by (length, lexicographic):
  the extra stable sort pass with a Python key function cost more
  than the big-int conversions it saved.
- `heapq.nsmallest` / heapify-and-pop for the dense shape: the dense
  test's isolated-heavy vertex forces Kruskal to examine almost
  every edge before connecting, so partial selection saves nothing
  and per-pop Python calls cost more than one C sort.
- Boruvka / Prim with a heap: more Python-level work per edge at
  these sizes than one sort plus a linear scan.
