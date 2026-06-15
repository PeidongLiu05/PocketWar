import numpy as np

BOARD_W = 26
BOARD_H = 16

PIECE_FEAT_DIM = 8
MAX_STACK = 3

MY_STACK_BASE = 0
ENEMY_STACK_BASE = MY_STACK_BASE + MAX_STACK * PIECE_FEAT_DIM   # 24
TERRAIN_BASE = ENEMY_STACK_BASE + MAX_STACK * PIECE_FEAT_DIM     # 48
MASK_BASE = TERRAIN_BASE + 2                                      # 50

NUM_CHANNELS = MASK_BASE + 2                                      # 52

PIECE_TYPE_BINARY = {
    "PLAYER_HQ":            (1, 0, 0),
    "ARMY_HQ":              (0, 1, 1),
    "DIVISION":             (0, 0, 0),
    "TANK_BRIGADE":         (0, 0, 1),
    "ARTILLERY_REGIMENT":   (0, 1, 0),
}

MAX_ATK = 800.0
MAX_DEF = 400.0


def hex_distance(a, b):
    ax = a[0] - (a[1] - (a[1] & 1)) // 2
    az = a[1]
    ay = -ax - az
    bx = b[0] - (b[1] - (b[1] & 1)) // 2
    bz = b[1]
    by = -bx - bz
    return (abs(ax - bx) + abs(ay - by) + abs(az - bz)) // 2


def hex_neighbors(x, y):
    if y % 2 == 0:
        return [
            (x - 1, y), (x + 1, y),
            (x - 1, y - 1), (x, y - 1),
            (x - 1, y + 1), (x, y + 1),
        ]
    else:
        return [
            (x - 1, y), (x + 1, y),
            (x, y - 1), (x + 1, y - 1),
            (x, y + 1), (x + 1, y + 1),
        ]


def reachable_positions(start, max_range, blocked_positions):
    visited = set()
    frontier = [(start[0], start[1], 0)]
    visited.add(start)
    results = set()
    while frontier:
        cx, cy, dist = frontier.pop()
        for nx, ny in hex_neighbors(cx, cy):
            if (nx, ny) in visited:
                continue
            if not (0 <= nx < BOARD_W and 0 <= ny < BOARD_H):
                continue
            nd = dist + 1
            if nd > max_range:
                continue
            visited.add((nx, ny))
            if (nx, ny) not in blocked_positions:
                results.add((nx, ny))
                frontier.append((nx, ny, nd))
    return results


def attack_reachable_positions(start, max_range, enemy_positions):
    results = set()
    frontier = [(start[0], start[1], 0)]
    visited = {start}
    while frontier:
        cx, cy, dist = frontier.pop()
        for nx, ny in hex_neighbors(cx, cy):
            if (nx, ny) in visited:
                continue
            if not (0 <= nx < BOARD_W and 0 <= ny < BOARD_H):
                continue
            nd = dist + 1
            if nd > max_range:
                continue
            visited.add((nx, ny))
            if (nx, ny) in enemy_positions:
                results.add((nx, ny))
            frontier.append((nx, ny, nd))
    return results


def _fill_layer(state, base, pieces_sorted):
    for layer_idx, p in enumerate(pieces_sorted[:MAX_STACK]):
        ch = base + layer_idx * PIECE_FEAT_DIM
        x, y = p["pos"]["x"], p["pos"]["y"]
        state[ch, y, x] = 1.0
        state[ch + 1, y, x] = p["hp"] / p["maxHp"]
        state[ch + 2, y, x] = p["atk"] / MAX_ATK
        state[ch + 3, y, x] = p["def"] / MAX_DEF
        can_act = 1.0 if (p.get("actionType") is None and p.get("mountStunTurns", 0) == 0) else 0.0
        state[ch + 4, y, x] = can_act
        bits = PIECE_TYPE_BINARY.get(p["type"], (0, 0, 0))
        for bit_idx, val in enumerate(bits):
            state[ch + 5 + bit_idx, y, x] = val


def build_state(pieces_api, towns, mountains, my_player, enemy_player):
    H, W = BOARD_H, BOARD_W
    state = np.zeros((NUM_CHANNELS, H, W), dtype=np.float32)

    town_set = {(t["x"], t["y"]) for t in towns}
    mountain_set = {(m["x"], m["y"]) for m in mountains}

    my_by_pos = {}
    enemy_by_pos = {}
    for p in pieces_api:
        xy = (p["pos"]["x"], p["pos"]["y"])
        if p["owner"] == my_player:
            my_by_pos.setdefault(xy, []).append(p)
        elif p["owner"] == enemy_player:
            enemy_by_pos.setdefault(xy, []).append(p)

    for xy, pieces in my_by_pos.items():
        pieces_sorted = sorted(pieces, key=lambda p: p.get("id", ""))
        _fill_layer(state, MY_STACK_BASE, pieces_sorted)

    for xy, pieces in enemy_by_pos.items():
        pieces_sorted = sorted(pieces, key=lambda p: p.get("id", ""))
        _fill_layer(state, ENEMY_STACK_BASE, pieces_sorted)

    for y in range(H):
        for x in range(W):
            xy = (x, y)
            state[TERRAIN_BASE, y, x] = 1.0 if xy in town_set else 0.0
            state[TERRAIN_BASE + 1, y, x] = 1.0 if xy in mountain_set else 0.0

    pos_map = {}
    for p in pieces_api:
        xy = (p["pos"]["x"], p["pos"]["y"])
        pos_map.setdefault(xy, []).append(p)

    move_mask = np.zeros((H, W), dtype=np.float32)
    attack_mask = np.zeros((H, W), dtype=np.float32)

    for p in pieces_api:
        if p["owner"] != my_player:
            continue
        if p.get("actionType") is not None or p.get("mountStunTurns", 0) > 0:
            continue
        sx, sy = p["pos"]["x"], p["pos"]["y"]
        mr = p.get("moveRange", 1)
        ar = p.get("attackRange", 1)

        for y in range(H):
            for x in range(W):
                if x == sx and y == sy:
                    continue
                d = hex_distance((sx, sy), (x, y))
                if d <= mr:
                    targets = pos_map.get((x, y), [])
                    if not any(t["owner"] != my_player for t in targets):
                        friendlies = [t for t in targets if t["owner"] == my_player]
                        if len(friendlies) < 3:
                            move_mask[y, x] = 1.0
                if 1 <= d <= ar:
                    targets = pos_map.get((x, y), [])
                    if any(t["owner"] != my_player for t in targets):
                        attack_mask[y, x] = 1.0

    state[MASK_BASE, :, :] = move_mask
    state[MASK_BASE + 1, :, :] = attack_mask

    return state