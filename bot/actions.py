import numpy as np

BOARD_W = 26
BOARD_H = 16

NUM_AGENTS = 38
ACTIONS_PER_AGENT = 57

PIECE_ORDER = [
    "A-总部", "A-1军", "A-2军", "A-3军",
    "A-坦克1旅", "A-炮兵1团", "A-步兵1师", "A-步兵2师", "A-步兵3师",
    "A-坦克2旅", "A-炮兵2团", "A-步兵4师", "A-步兵5师", "A-步兵6师",
    "A-坦克3旅", "A-炮兵3团", "A-步兵7师", "A-步兵8师", "A-步兵9师",
    "B-总部", "B-1军", "B-2军", "B-3军",
    "B-坦克1旅", "B-炮兵1团", "B-步兵1师", "B-步兵2师", "B-步兵3师",
    "B-坦克2旅", "B-炮兵2团", "B-步兵4师", "B-步兵5师", "B-步兵6师",
    "B-坦克3旅", "B-炮兵3团", "B-步兵7师", "B-步兵8师", "B-步兵9师",
]

PIECE_ORDER_SET = frozenset(PIECE_ORDER)


def piece_to_agents(pieces_api):
    pieces_by_id = {p["id"]: p for p in pieces_api}
    result = []
    for agent_idx, name in enumerate(PIECE_ORDER):
        p = pieces_by_id.get(name)
        if p is not None:
            result.append(p)
        else:
            result.append(None)
    return result


def build_action_mask(agents, legal_action_strs):
    parsed = {}
    for s in legal_action_strs:
        if s == "END_TURN:" or not s:
            continue
        parts = s.split(":")
        atype = parts[0]
        pid = parts[1]
        x, y = int(parts[2].split(",")[0]), int(parts[2].split(",")[1])
        if pid not in parsed:
            parsed[pid] = {"moves": [], "attacks": []}
        if atype == "MOVE":
            parsed[pid]["moves"].append((x, y))
        elif atype == "ATTACK":
            parsed[pid]["attacks"].append((x, y))

    mask = np.zeros((NUM_AGENTS, ACTIONS_PER_AGENT), dtype=np.float32)

    moves_list = [None] * NUM_AGENTS
    attacks_list = [None] * NUM_AGENTS

    for i, piece in enumerate(agents):
        if piece is None:
            mask[i, 0] = 1.0
            continue

        pid = piece["id"]
        entry = parsed.get(pid)
        if entry is None or (not entry["moves"] and not entry["attacks"]):
            mask[i, 0] = 1.0
            continue

        moves = sorted(entry["moves"], key=lambda p: p[1] * BOARD_W + p[0])
        attacks = sorted(entry["attacks"], key=lambda p: p[1] * BOARD_W + p[0])

        mask[i, 0] = 1.0

        for j, pos in enumerate(moves[:19]):
            mask[i, 1 + j] = 1.0

        for j, pos in enumerate(attacks[:37]):
            mask[i, 20 + j] = 1.0

        moves_list[i] = moves
        attacks_list[i] = attacks

    return mask, moves_list, attacks_list


def decode_action(agent_idx, action_idx, moves_list, attacks_list):
    if action_idx == 0:
        return None

    if 1 <= action_idx <= 19:
        moves = moves_list[agent_idx]
        if moves is None or action_idx - 1 >= len(moves):
            return None
        x, y = moves[action_idx - 1]
        return ("MOVE", x, y)

    if 20 <= action_idx <= 56:
        attacks = attacks_list[agent_idx]
        if attacks is None or action_idx - 20 >= len(attacks):
            return None
        x, y = attacks[action_idx - 20]
        return ("ATTACK", x, y)

    return None


def build_action_request(action_type, piece_id, to_x, to_y):
    return {
        "actionType": action_type,
        "pieceId": piece_id,
        "toX": to_x,
        "toY": to_y,
    }


def legal_action_string(action_type, piece_id, x, y):
    return f"{action_type}:{piece_id}:{x},{y}"


def hex_distance(a, b):
    ax = a[0] - (a[1] - (a[1] & 1)) // 2
    az = a[1]
    ay = -ax - az
    bx = b[0] - (b[1] - (b[1] & 1)) // 2
    bz = b[1]
    by = -bx - bz
    return (abs(ax - bx) + abs(ay - by) + abs(az - bz)) // 2


def compute_legal_action_strs(state_data):
    pieces = state_data["pieces"]
    current_turn = state_data["currentTurn"]

    pos_pieces = {}
    for p in pieces:
        xy = (p["pos"]["x"], p["pos"]["y"])
        pos_pieces.setdefault(xy, []).append(p)

    legal = []

    for p in pieces:
        if p["owner"] != current_turn:
            continue
        if p.get("actionType") is not None:
            continue

        pid = p["id"]
        sx, sy = p["pos"]["x"], p["pos"]["y"]
        mount_stunned = p.get("mountStunTurns", 0) > 0

        if not mount_stunned:
            mr = p.get("moveRange", 1)
            for y in range(BOARD_H):
                for x in range(BOARD_W):
                    if x == sx and y == sy:
                        continue
                    d = hex_distance((sx, sy), (x, y))
                    if d > mr:
                        continue
                    targets = pos_pieces.get((x, y), [])
                    if any(t["owner"] != current_turn for t in targets):
                        continue
                    friendlies = [t for t in targets if t["owner"] == current_turn]
                    if len(friendlies) >= 3:
                        continue
                    legal.append(f"MOVE:{pid}:{x},{y}")

        ar = p.get("attackRange", 1)
        for y in range(BOARD_H):
            for x in range(BOARD_W):
                d = hex_distance((sx, sy), (x, y))
                if d < 1 or d > ar:
                    continue
                targets = pos_pieces.get((x, y), [])
                if any(t["owner"] != current_turn for t in targets):
                    legal.append(f"ATTACK:{pid}:{x},{y}")

    legal.append("END_TURN:")
    return legal
