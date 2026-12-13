"""Minimum spanning tree weight, exact, fast.

Reads the only file in /input (<id>.in), writes /output/<id>.out:
the MST total weight, or -1 when the graph is disconnected (n == 1 -> 0).

Method: Kruskal. The parsed integers are sliced into parallel u/v/w
lists (C-level strided copies) and the edge indices are sorted with
``idx.sort(key=ws.__getitem__)``: the key decoration and the sort both
run in C, comparing the weights directly. This avoids packing every
edge into a ~94-bit integer (a Python-level list comprehension over
all edges) and then sorting those big integers; locally it cut the
total time over the eight RULES shapes by about a fifth. Union-find
with path halving is inlined; the scan stops as soon as n - 1 edges
are taken. Unions attach the larger root label under the smaller, so
a component's root is its minimum vertex label and the union step
needs no size/rank array lookups; with the shapes' random label and
weight order the trees stay shallow (max depth 15 locally, on the
long-chain shape), and path halving compresses what depth there is.
Weights and the total stay exact Python integers throughout (the
answer can exceed 2**63).

Parsing is the hot spot at 100k edges, so the input bytes are turned
into a JSON integer list (separators translated to commas, in C) and
parsed by the standard library's C JSON scanner (_json, the accelerator
behind json.loads) instead of splitting into ~300k byte tokens and
converting each in Python. The input format is guaranteed plain decimal
integers separated by single spaces and LF, which makes this exact.
If the C scanner is unavailable, fall back to map(int, data.split()).
"""
import os

try:
    from _json import make_scanner as _make_scanner
except ImportError:  # pragma: no cover - CPython always ships _json
    _make_scanner = None

_SEP_TO_COMMA = bytes.maketrans(b" \n", b",,")


class _ScannerContext:
    """Attributes the C JSON scanner reads from its context object."""

    object_hook = None
    object_pairs_hook = None
    parse_int = int
    parse_float = float
    parse_constant = float
    strict = True
    memo = {}


def _parse(data):
    if _make_scanner is not None:
        scan = _make_scanner(_ScannerContext())
        # Trailing separator became a comma; the appended 0 completes the
        # list and is dropped because every slice below is only ever
        # indexed below m (the dummy lands at us[m] / vs[m]).
        return scan("[" + data.translate(_SEP_TO_COMMA).decode("ascii") + "0]", 0)[0]
    return list(map(int, data.split()))


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    nums = _parse(data)
    n = nums[0]
    m = nums[1]

    if n == 1:
        answer = 0
    elif m < n - 1:
        # Too few edges to span n vertices: disconnected for sure,
        # so skip slicing and sorting altogether.
        answer = -1
    else:
        us = nums[2::3]
        vs = nums[3::3]
        ws = nums[4::3]
        # With exactly n - 1 edges there is at most one spanning tree:
        # if the edges are acyclic they are that tree (sum is the MST
        # weight), and any cycle or loop leaves the graph disconnected.
        # Either way the union-find scan below decides without sorting,
        # so iterate the range directly instead of materialising it.
        if m > n - 1:
            idx = list(range(m))
            idx.sort(key=ws.__getitem__)
        else:
            idx = range(m)
        parent = list(range(n))
        need = n - 1
        total = 0
        answer = -1
        for i in idx:
            u = us[i]
            v = vs[i]
            ru = parent[u]
            rv = parent[v]
            # Same direct parent (covers loops u == v and both endpoints
            # already hanging off one root) => same component, skip the
            # find walks entirely. Most rejected edges die here.
            if ru == rv:
                continue
            while parent[ru] != ru:
                parent[ru] = parent[parent[ru]]
                ru = parent[ru]
            while parent[rv] != rv:
                parent[rv] = parent[parent[rv]]
                rv = parent[rv]
            # Repoint the endpoints themselves at their roots (the
            # halving above only compresses nodes above them). This
            # makes the direct-parent test at the top hit far more
            # often on later edges; locally ~5% off the eight shapes.
            # Safe before the union below: if a root is then attached
            # under the other, the endpoint still reaches it via ru/rv.
            parent[u] = ru
            parent[v] = rv
            if ru == rv:
                continue
            # Root of a component is its minimum label: attach the
            # larger root under the smaller, no size array needed.
            if ru < rv:
                parent[rv] = ru
            else:
                parent[ru] = rv
            total += ws[i]
            need -= 1
            if not need:
                answer = total
                break

    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "w") as f:
        f.write(str(answer) + "\n")


if __name__ == "__main__":
    main()
