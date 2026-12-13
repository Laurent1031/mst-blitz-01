[![make.fun · u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa?utm_source=github&utm_medium=readme&utm_campaign=mst-blitz-01)
[![rank](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/Laurent1031/mst-blitz-01/rank.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=mst-blitz-01)
[![reward](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/Laurent1031/mst-blitz-01/reward.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa?utm_source=github&utm_medium=readme&utm_campaign=mst-blitz-01)

# Minimum Spanning Tree Blitz — fastest solver

Entry for the make.fun bounty "Minimum Spanning Tree Blitz: Fastest
Solver Wins"
(https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa).

`main.py` (Python 3.13, standard library only) reads the graph from
the only file in `/input` (`<id>.in`: first line `n m`, then `m` lines
of `u v w`, 0-based, `0 <= w < 2^62`, `n <= 50000`, `m <= 100000`) and
writes the exact total weight of a minimum spanning tree to
`/output/<id>.out`, or `-1` when the graph is disconnected
(`n == 1` answers `0`).

Approach in one line: C-scanner integer parsing, edges cut into
parallel `u`/`v`/`w` lists by strided slicing and ordered by an
index sort keyed on the weights, then Kruskal with an inlined
union-find (min-label union, path halving, same-parent quick skip,
early exit at `n - 1` edges). See `STRATEGY.md` for details and the
alternatives that were measured and rejected.

## License

MIT — see `LICENSE`.
