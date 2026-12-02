# Bitboard core for tiny-checkers (verified against e2 array engine)
# Search: iterative alpha-beta over 32-square bitboards (men + kings per side).
# Move gen uses precomputed NSTEP/NJUMP tables; captures are mandatory and
# searched recursively; interior nodes evaluate material + king placement.
# masks: bp black men, bk black kings, wp white men, wk white kings. bit i = 1<<i
# s: 0 = black to move, 1 = white to move
SQN = "abcdefgh"
SQ = [SQN[(r % 2) + 2 * k] + str(r + 1) for r in range(8) for k in range(4)]
def _rc(i): return i // 4, (i % 4) * 2 + (i // 4) % 2
IDX = {s: i for i, s in enumerate(SQ)}
DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
# forward dir indices: black = 2,3 (dr=+1); white = 0,1
NSTEP = [[] for _ in range(32)]   # (d, dest)
NJUMP = [[] for _ in range(32)]   # (d, over, land)
for i in range(32):
    r, c = _rc(i)
    for d, (dr, dc) in enumerate(DIRS):
        r2, c2 = r + dr, c + dc
        if 0 <= r2 < 8 and 0 <= c2 < 8:
            j = IDX[SQN[c2] + str(r2 + 1)]
            NSTEP[i].append((d, j))
            r3, c3 = r + 2 * dr, c + 2 * dc
            if 0 <= r3 < 8 and 0 <= c3 < 8:
                NJUMP[i].append((d, j, IDX[SQN[c3] + str(r3 + 1)]))

def parse(pos):
    p = pos.split()
    bp = bk = wp = wk = 0
    for i, ch in enumerate(p[0]):
        if ch == "b": bp |= 1 << i
        elif ch == "B": bk |= 1 << i
        elif ch == "w": wp |= 1 << i
        elif ch == "W": wk |= 1 << i
    return bp, bk, wp, wk, (0 if p[1] == "b" else 1)

def to_str(bp, bk, wp, wk, s):
    out = ""
    for i in range(32):
        if bp >> i & 1: out += "b"
        elif bk >> i & 1: out += "B"
        elif wp >> i & 1: out += "w"
        elif wk >> i & 1: out += "W"
        else: out += "."
    return out + (" b " if s == 0 else " w ") + "0"

def gen_caps(bp, bk, wp, wk, s, i, king, path, caps, out):
    any_ = False
    em = (wp | wk) if s == 0 else (bp | bk)
    own = (bp | bk) if s == 0 else (wp | wk)
    lo, hi = (0, 3) if king else ((2, 3) if s == 0 else (0, 1))
    for d, m in NSTEP[i]:
        if d < lo or d > hi: continue
        if not (em >> m) & 1: continue
        for d2, ov, l in NJUMP[i]:
            if d2 != d: continue
            if (own | em) >> l & 1 and l != path[0]: continue
            any_ = True
            if (not king) and ((s == 0 and l >= 28) or (s == 1 and l < 4)):
                out.append((path + [l], caps + [m]))
                continue
            nbp, nbk, nwp, nwk = bp, bk, wp, wk
            bi, bm, bl = 1 << i, 1 << m, 1 << l
            if s == 0:
                if king: nbk = (nbk & ~bi) | bl
                else: nbp = (nbp & ~bi) | bl
                nwp &= ~bm; nwk &= ~bm
            else:
                if king: nwk = (nwk & ~bi) | bl
                else: nwp = (nwp & ~bi) | bl
                nbp &= ~bm; nbk &= ~bm
            gen_caps(nbp, nbk, nwp, nwk, s, l, king, path + [l], caps + [m], out)
    if not any_ and caps:
        out.append((path, caps))
def legal(bb, s):
    bp, bk, wp, wk = bb
    caps = []
    kings = bk if s == 0 else wk
    men = bp if s == 0 else wp
    for grp, king in ((kings, True), (men, False)):
        b = grp
        while b:
            i = (b & -b).bit_length() - 1
            b &= b - 1
            gen_caps(bp, bk, wp, wk, s, i, king, [i], [], caps)
    if caps: return caps
    out = []
    own = (bp | bk) if s == 0 else (wp | wk)
    allp = bp | bk | wp | wk
    lo, hi = (2, 3) if s == 0 else (0, 1)
    b = own
    while b:
        i = (b & -b).bit_length() - 1
        b &= b - 1
        king = ((bk if s == 0 else wk) >> i) & 1
        dirs = range(0, 4) if king else range(lo, hi + 1)
        for d in dirs:
            for dd, m in NSTEP[i]:
                if dd != d: continue
                if allp >> m & 1: continue
                promo = (not king) and ((s == 0 and m >= 28) or (s == 1 and m < 4))
                out.append(((i, m), promo))
    return out

def play(bb, s, mv):
    bp, bk, wp, wk = bb
    i, m = mv[0]
    promo = mv[1]
    bi, bm = 1 << i, 1 << m
    if s == 0:
        if bk >> i & 1:
            bk = (bk & ~bi) | bm
        else:
            bp &= ~bi
            if promo: bk |= bm
            else: bp |= bm
    else:
        if wk >> i & 1:
            wk = (wk & ~bi) | bm
        else:
            wp &= ~bi
            if promo: wk |= bm
            else: wp |= bm
    return (bp, bk, wp, wk)

def play_cap(bb, s, mv):
    # mv = (path tuple, caps tuple) — remove jumped pieces as jumped
    bp, bk, wp, wk = bb
    path, caps = mv
    i, l = path[0], path[-1]
    king = ((bk if s == 0 else wk) >> i) & 1
    bi, bl = 1 << i, 1 << l
    if s == 0:
        if king: bk = (bk & ~bi) | bl
        else: bp = (bp & ~bi) | bl
        for c in caps:
            cm = 1 << c
            wp &= ~cm; wk &= ~cm
    else:
        if king: wk = (wk & ~bi) | bl
        else: wp = (wp & ~bi) | bl
        for c in caps:
            cm = 1 << c
            bp &= ~cm; bk &= ~cm
    return (bp, bk, wp, wk)

def mstr(mv):
    if isinstance(mv[0], tuple) and isinstance(mv[0][0], int):
        return "".join(SQ[i] for i in mv[0])
    return ""

MEN_TAB = [
     0,  4,  4,  4,
     4,  8,  8,  4,
     6, 12, 12,  6,
    10, 16, 16, 10,
    14, 20, 20, 14,
    18, 24, 24, 18,
    22, 28, 28, 22,
    40, 34, 34, 40,
]
KING_TAB = [
    20, 24, 24, 20,
    24, 30, 30, 24,
    24, 30, 30, 24,
    20, 24, 24, 20,
    20, 24, 24, 20,
    20, 24, 24, 20,
    18, 22, 22, 18,
    16, 18, 18, 16,
]

def evaluate(bb, s):
    bp, bk, wp, wk = bb
    sc = 0
    n = (bp | bk | wp | wk).bit_count()
    end = n <= 8
    b = bp
    while b:
        i = (b & -b).bit_length() - 1
        b &= b - 1
        sc += 100 + MEN_TAB[i]
    b = bk
    while b:
        i = (b & -b).bit_length() - 1
        b &= b - 1
        sc += 265 + (KING_TAB[i] if not end else 0)
    b = wp
    while b:
        i = (b & -b).bit_length() - 1
        b &= b - 1
        sc -= 100 + MEN_TAB[31 - i]
    b = wk
    while b:
        i = (b & -b).bit_length() - 1
        b &= b - 1
        sc -= 265 + (KING_TAB[31 - i] if not end else 0)
    if sc > 0:
        sc += (24 - n) * (6 if not end else 14)
    elif sc < 0:
        sc -= (24 - n) * (6 if not end else 14)
    return sc if s == 0 else -sc
# e3.py: bitboard engine (bbcore) + alpha-beta search + env client
import json, os, sys, time, urllib.request, urllib.error

ENV = os.environ.get("MAKEFUN_ENV_URL", "")
BUDGET = int(os.environ.get("TC_NODES") or 20000)

def post(path, body):
    req = urllib.request.Request(ENV + path, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        sys.exit(f"{path}: HTTP {e.code} {e.read().decode(errors='replace')}")

NODES = 0
ABORT = False
TT = {}
KILL = {}

def search(bb, s, depth, alpha, beta, quiet, ply):
    global NODES, ABORT
    NODES += 1
    if NODES >= BUDGET:
        ABORT = True
        return 0
    key = (bb, s, quiet if quiet < 8 else 8)
    e = TT.get(key)
    tm = -1
    if e is not None:
        if e[0] >= depth:
            if e[1] >= beta: return e[1]
            if e[1] > alpha: alpha = e[1]
        tm = e[2]
    if quiet >= 40: return 0
    ms = legal(bb, s)
    if not ms: return -30000 + quiet
    cap = isinstance(ms[0][0], tuple) and len(ms[0]) == 2 and isinstance(ms[0][1], tuple)
    # capture mv = (path_list, caps_list); step mv = ((i, m), promo) — so the
    # reliable discriminator is simply the path's type (list vs tuple)
    iscap = isinstance(ms[0][0], list)
    if depth <= 0 and not iscap: return evaluate(bb, s)
    if depth < -10: return evaluate(bb, s)
    if len(ms) > 1:
        k1, k2 = KILL.get(ply, (-1, -1))
        def orank(mv):
            f, t = mv[0][0], mv[0][-1]
            ncaps = len(mv[1]) if isinstance(mv[1], tuple) else 0
            fk = f * 32 + t
            return (-ncaps, -(fk == tm), -(fk == k1), -(fk == k2))
        ms.sort(key=orank)
    best = -30000
    bm = -1
    a0 = alpha
    nd = depth if iscap else depth - 1
    for mv in ms:
        iscap_m = isinstance(mv[0], list)
        if iscap_m:
            nb = play_cap(bb, s, mv)
            q = 0
        else:
            nb = play(bb, s, mv)
            q = quiet + 1
        v = -search(nb, 1 - s, nd, -beta, -alpha, q, ply + 1)
        if ABORT: return 0
        fk = mv[0][0] * 32 + mv[0][-1]
        if v > best:
            best, bm = v, fk
        if v > alpha: alpha = v
        if alpha >= beta:
            if not iscap_m:
                KILL[ply] = (fk, KILL.get(ply, (-1, -1))[0])
                HIST[(mv[0][0], mv[0][-1])] = HIST.get((mv[0][0], mv[0][-1]), 0) + depth * depth
            break
    TT[key] = (depth, best if alpha > a0 else a0, bm)
    return best

def choose(pos, legals, quiet):
    global NODES, ABORT, TT, KILL, HIST
    bb = parse(pos)[:4]
    s = parse(pos)[4]
    ms = legal(bb, s)
    strs = ["".join(SQ[i] for i in mv[0]) for mv in ms]
    if len(ms) == 1: return strs[0]
    NODES = 0; ABORT = False; KILL = {}; HIST = {}
    if len(TT) > 1500000: TT.clear()
    order = list(range(len(ms)))
    besti = 0
    vals = [0] * len(ms)
    for d in range(1, 40):
        alpha = -30000
        cur = -1
        for j in order:
            mv = ms[j]
            if isinstance(mv[0], list):
                nb = play_cap(bb, s, mv); q = 0
            else:
                nb = play(bb, s, mv); q = quiet + 1
            v = -search(nb, 1 - s, d - 1, -30000, -alpha, q, 1)
            if ABORT: break
            vals[j] = v
            if v > alpha: alpha, cur = v, j
        if ABORT and cur >= 0: besti = cur
        elif not ABORT:
            if cur >= 0: besti = cur
            order.sort(key=lambda j: -vals[j])
        if alpha > 29000: break
    return strs[besti]

t0 = time.time()
nmoves = 0
while True:
    g = post("/game", {})
    if g["status"] == "done": break
    while g["status"] == "your_move":
        mv = choose(g["position"], g["legal_moves"], g.get("no_capture_plies", 0))
        nmoves += 1
        g = post("/move", {"game": g["game"], "move": mv})
    print("RES %s %s %s" % (g.get("opponent_rating"), g.get("colour"), g.get("outcome")), file=sys.stderr)
print("TIME %.1f moves %d" % (time.time() - t0, nmoves), file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)