"""A deliberately different distance oracle for tests: Floyd-Warshall on an
explicit edge list.  It shares no code with opus_ref.graph."""

INF = float('inf')


def all_pairs(n, edges):
    d = [[INF] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for i, j in edges:
        d[i][j] = d[j][i] = 1
    for k in range(n):
        dk = d[k]
        for i in range(n):
            dik = d[i][k]
            if dik == INF:
                continue
            di = d[i]
            for j in range(n):
                v = dik + dk[j]
                if v < di[j]:
                    di[j] = v
    return d


def restricted_all_pairs(vertices, edges):
    """Floyd-Warshall on the subgraph induced by `vertices` (a list)."""
    pos = {v: k for k, v in enumerate(vertices)}
    sub = [(pos[i], pos[j]) for i, j in edges if i in pos and j in pos]
    return pos, all_pairs(len(vertices), sub)
