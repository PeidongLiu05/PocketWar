"""
Pure Python PocketWar game engine — mirrors Java GameService exactly.
"""

import math
import random
import uuid
import heapq

# ── Board ──────────────────────────────────────────────────────────────
BOARD_W = 26
BOARD_H = 16
MAX_STACK = 3

# ── Piece stats (must match GameService.java) ──────────────────────────
DIV_HP = 3500.0
DIV_ATK = 500.0
DIV_DEF = 300.0

TANK_BRIGADE_HP = 2000.0
TANK_BRIGADE_ATK = 800.0
TANK_BRIGADE_DEF = 400.0

ARTILLERY_HP = 1000.0
ARTILLERY_ATK = 400.0
ARTILLERY_DEF = 200.0

PLAYER_HQ_HP = 500.0
PLAYER_HQ_ATK = 100.0
PLAYER_HQ_DEF = 100.0

ARMY_HQ_HP = 300.0
ARMY_HQ_ATK = 80.0
ARMY_HQ_DEF = 80.0

DEBUFF_ARMY = 0.7
DEBUFF_PLAYER = 0.6
DAMAGE_MIN = 30.0
TOWN_BUFF = 1.6
MOUNTAIN_BUFF = 1.3


# ── Hex utilities ─────────────────────────────────────────────────────
def hex_distance(ax, ay, bx, by):
    axc = ax - (ay - (ay & 1)) // 2
    az = ay
    ayc = -axc - az
    bxc = bx - (by - (by & 1)) // 2
    bz = by
    byc = -bxc - bz
    return (abs(axc - bxc) + abs(ayc - byc) + abs(az - bz)) // 2


def hex_neighbors(x, y):
    if y % 2 == 0:
        return [(x - 1, y), (x + 1, y),
                (x - 1, y - 1), (x, y - 1),
                (x - 1, y + 1), (x, y + 1)]
    else:
        return [(x - 1, y), (x + 1, y),
                (x, y - 1), (x + 1, y - 1),
                (x, y + 1), (x + 1, y + 1)]


def is_adjacent(ax, ay, bx, by):
    return hex_distance(ax, ay, bx, by) == 1


# ── Piece / State types ────────────────────────────────────────────────
PIECE_TYPES = ("DIVISION", "TANK_BRIGADE", "ARTILLERY_REGIMENT",
               "ARMY_HQ", "PLAYER_HQ")

PLAYERS = ("PLAYER_A", "PLAYER_B")


def opponent(p):
    return "PLAYER_B" if p == "PLAYER_A" else "PLAYER_A"


# ── GameState ──────────────────────────────────────────────────────────
class GameState:
    __slots__ = ("game_id", "pieces", "towns", "mountains",
                 "current_turn", "is_game_over", "winner",
                 "destroyed_hq", "last_turn_attacks")

    def __init__(self):
        self.game_id = uuid.uuid4().hex[:12]
        self.pieces = []            # list of Piece dicts
        self.towns = []              # list of (x,y)
        self.mountains = []          # list of (x,y)
        self.current_turn = "PLAYER_A"
        self.is_game_over = False
        self.winner = None
        self.destroyed_hq = set()    # set of piece ids
        self.last_turn_attacks = []  # list of AttackRecord


def make_piece(pid, owner, ptype, x, y, parent_id=None):
    hp = max_hp = atk = atk_range = mv_range = 0
    is_hq = False

    if ptype == "DIVISION":
        hp = max_hp = DIV_HP
        atk = DIV_ATK
        atk_range = 1
        mv_range = 1
    elif ptype == "TANK_BRIGADE":
        hp = max_hp = TANK_BRIGADE_HP
        atk = TANK_BRIGADE_ATK
        atk_range = 2
        mv_range = 2
    elif ptype == "ARTILLERY_REGIMENT":
        hp = max_hp = ARTILLERY_HP
        atk = ARTILLERY_ATK
        atk_range = 3
        mv_range = 1
    elif ptype == "ARMY_HQ":
        hp = max_hp = ARMY_HQ_HP
        atk = ARMY_HQ_ATK
        atk_range = 1
        mv_range = 1
        is_hq = True
    elif ptype == "PLAYER_HQ":
        hp = max_hp = PLAYER_HQ_HP
        atk = PLAYER_HQ_ATK
        atk_range = 1
        mv_range = 1
        is_hq = True

    return {
        "id": pid,
        "owner": owner,
        "type": ptype,
        "pos": {"x": x, "y": y},
        "hp": hp,
        "maxHp": max_hp,
        "atk": atk,
        "def": (DIV_DEF if ptype == "DIVISION" else
                TANK_BRIGADE_DEF if ptype == "TANK_BRIGADE" else
                ARTILLERY_DEF if ptype == "ARTILLERY_REGIMENT" else
                ARMY_HQ_DEF if ptype in ("ARMY_HQ",) else
                PLAYER_HQ_DEF),
        "moveRange": mv_range,
        "attackRange": atk_range,
        "hasMoved": False,
        "actionType": None,
        "parentPieceId": parent_id,
        "isHeadquarters": is_hq,
        "mountStunTurns": 0,
    }


# ── GameEngine ─────────────────────────────────────────────────────────
class GameEngine:
    def __init__(self, rand=None):
        self.rand = rand or random.Random()
        self.state = None

    # ──────── public API ────────

    def new_game(self, seed=None, strength=0.0):
        self.rand = random.Random(seed) if seed is not None else random.Random()
        state = GameState()

        # Terrain
        state.towns = []
        state.towns.extend(self._generate_towns(1, 9))
        state.towns.extend(self._generate_towns(16, 24))
        state.mountains = []
        state.mountains.extend(self._generate_mountains(0, 12))
        state.mountains.extend(self._generate_mountains(13, 25))

        # Pieces
        state.pieces = self._init_pieces()

        # Perturbation before mountain stun
        if strength > 0:
            self._perturb_positions(state.pieces, strength)
            self._perturb_terrain(state, strength)

        # Mountain stun
        mtn_set = set(state.mountains)
        for p in state.pieces:
            xy = (p["pos"]["x"], p["pos"]["y"])
            if xy in mtn_set:
                p["mountStunTurns"] = 3

        self.state = state
        return state

    def get_legal_actions(self):
        """Return list of action strings matching backend format."""
        state = self.state
        actions = []
        for p in state.pieces:
            if p["owner"] != state.current_turn:
                continue
            if p["actionType"] is not None:
                continue
            rng = max(p["moveRange"], p["attackRange"])
            cx, cy = p["pos"]["x"], p["pos"]["y"]

            # Optimisation: scan only bounding box around piece
            x0 = max(0, cx - rng)
            x1 = min(BOARD_W - 1, cx + rng)
            y0 = max(0, cy - rng)
            y1 = min(BOARD_H - 1, cy + rng)

            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if x == cx and y == cy:
                        continue
                    d = hex_distance(cx, cy, x, y)
                    if d > rng:
                        continue
                    if d <= p["moveRange"] and self._can_move(p, x, y):
                        targets = self._pieces_at(x, y)
                        if not any(t["owner"] != p["owner"] for t in targets):
                            actions.append(f"MOVE:{p['id']}:{x},{y}")
                    if 1 <= d <= p["attackRange"] and self._has_enemy_at(x, y, p["owner"]):
                        actions.append(f"ATTACK:{p['id']}:{x},{y}")

        actions.append("END_TURN:")
        return actions

    def execute_action(self, action_str):
        """Execute one action string, return True if turn should switch."""
        state = self.state
        parts = action_str.split(":")
        atype = parts[0]

        if atype == "END_TURN":
            return self._switch_turn()

        pid = parts[1]
        piece = self._find_piece(pid)
        if piece is None:
            raise ValueError(f"Piece not found: {pid}")
        if piece["owner"] != state.current_turn:
            raise ValueError("Not your piece")
        if piece["actionType"] is not None:
            raise ValueError("Piece already acted")

        if atype == "MOVE":
            coords = parts[2].split(",")
            tx, ty = int(coords[0]), int(coords[1])
            if not self._can_move(piece, tx, ty):
                raise ValueError("Invalid move")
            old_x, old_y = piece["pos"]["x"], piece["pos"]["y"]
            piece["pos"]["x"] = tx
            piece["pos"]["y"] = ty
            piece["hasMoved"] = True
            piece["actionType"] = "MOVE"
            # Mountain stun on move-in
            if (tx, ty) in set(state.mountains):
                piece["mountStunTurns"] = 3
            return False  # same turn continues

        elif atype == "ATTACK":
            coords = parts[2].split(",")
            tx, ty = int(coords[0]), int(coords[1])
            if not self._can_attack(piece, tx, ty):
                raise ValueError("Invalid attack")
            targets = [t for t in self._pieces_at(tx, ty)
                       if t["owner"] != piece["owner"]]
            if not targets:
                raise ValueError("No enemy at target")

            atk_a = self._effective_atk(piece)

            target_ids = [t["id"] for t in targets]
            for t in targets:
                def_b = self._effective_def(t)
                base_dmg = atk_a * (atk_a / (atk_a + def_b))
                dmg = max(round(base_dmg), DAMAGE_MIN)
                new_hp = round(t["hp"] - dmg)
                if new_hp <= 0:
                    if t["isHeadquarters"]:
                        self.state.destroyed_hq.add(t["id"])
                    self.state.pieces.remove(t)
                else:
                    t["hp"] = new_hp

            piece["hasMoved"] = True
            piece["actionType"] = "ATTACK"
            self.state.last_turn_attacks.append({
                "attackerId": piece["id"],
                "targetIds": target_ids,
            })

            a = any(p["owner"] == "PLAYER_A" for p in self.state.pieces)
            b = any(p["owner"] == "PLAYER_B" for p in self.state.pieces)
            if not a or not b:
                self.state.is_game_over = True
                self.state.winner = "PLAYER_A" if a else "PLAYER_B"
            return False

        raise ValueError(f"Unknown action type: {atype}")

    def as_dict(self):
        """Return dict matching backend GameState JSON format."""
        s = self.state
        pieces_json = []
        for p in s.pieces:
            entry = dict(p)
            pieces_json.append(entry)
        return {
            "gameId": s.game_id,
            "currentTurn": s.current_turn,
            "pieces": pieces_json,
            "towns": [{"x": t[0], "y": t[1]} for t in s.towns],
            "mountains": [{"x": m[0], "y": m[1]} for m in s.mountains],
            "gameOver": s.is_game_over,
            "winner": s.winner,
            "destroyedHeadquarters": list(s.destroyed_hq),
            "lastTurnAttacks": s.last_turn_attacks,
        }

    # ──────── internal helpers ────────

    def _find_piece(self, pid):
        for p in self.state.pieces:
            if p["id"] == pid:
                return p
        return None

    def _pieces_at(self, x, y):
        return [p for p in self.state.pieces
                if p["pos"]["x"] == x and p["pos"]["y"] == y]

    def _has_enemy_at(self, x, y, owner):
        return any(p["owner"] != owner
                   for p in self.state.pieces
                   if p["pos"]["x"] == x and p["pos"]["y"] == y)

    def _can_move(self, piece, tx, ty):
        if piece["mountStunTurns"] > 0:
            return False
        if not (0 <= tx < BOARD_W and 0 <= ty < BOARD_H):
            return False
        if tx == piece["pos"]["x"] and ty == piece["pos"]["y"]:
            return False
        d = hex_distance(piece["pos"]["x"], piece["pos"]["y"], tx, ty)
        if d > piece["moveRange"]:
            return False
        targets = self._pieces_at(tx, ty)
        for t in targets:
            if t["owner"] != piece["owner"]:
                return False
        if len(targets) >= MAX_STACK:
            return False
        return True

    def _can_attack(self, piece, tx, ty):
        if not (0 <= tx < BOARD_W and 0 <= ty < BOARD_H):
            return False
        d = hex_distance(piece["pos"]["x"], piece["pos"]["y"], tx, ty)
        if d < 1 or d > piece["attackRange"]:
            return False
        return self._has_enemy_at(tx, ty, piece["owner"])

    def _terrain_mult(self, piece):
        m = 1.0
        xy = (piece["pos"]["x"], piece["pos"]["y"])
        if xy in set(self.state.towns):
            m *= TOWN_BUFF
        if xy in set(self.state.mountains):
            m *= MOUNTAIN_BUFF
        return m

    def _debuff_mult(self, piece):
        if piece["isHeadquarters"]:
            return 1.0
        m = 1.0
        if piece["parentPieceId"] and piece["parentPieceId"] in self.state.destroyed_hq:
            m *= DEBUFF_ARMY
        hq_id = "A-总部" if piece["owner"] == "PLAYER_A" else "B-总部"
        if hq_id in self.state.destroyed_hq:
            m *= DEBUFF_PLAYER
        return m

    def _effective_atk(self, piece):
        return round(piece["atk"] * self._debuff_mult(piece) * self._terrain_mult(piece))

    def _effective_def(self, piece):
        return round(piece["def"] * self._debuff_mult(piece) * self._terrain_mult(piece))

    def _is_game_over(self):
        a = any(p["owner"] == "PLAYER_A" for p in self.state.pieces)
        b = any(p["owner"] == "PLAYER_B" for p in self.state.pieces)
        return not a or not b

    def _has_legal_actions(self):
        for p in self.state.pieces:
            if p["owner"] != self.state.current_turn:
                continue
            if p["actionType"] is not None:
                continue
            rng = max(p["moveRange"], p["attackRange"])
            cx, cy = p["pos"]["x"], p["pos"]["y"]
            x0 = max(0, cx - rng)
            x1 = min(BOARD_W - 1, cx + rng)
            y0 = max(0, cy - rng)
            y1 = min(BOARD_H - 1, cy + rng)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if x == cx and y == cy:
                        continue
                    d = hex_distance(cx, cy, x, y)
                    if d > rng:
                        continue
                    if d <= p["moveRange"] and self._can_move(p, x, y):
                        return True
                    if 1 <= d <= p["attackRange"] and self._can_attack(p, x, y):
                        return True
        return False

    def _switch_turn(self, depth=0):
        if depth > 20:
            self.state.is_game_over = True
            self.state.winner = None
            return True

        s = self.state
        s.last_turn_attacks = []
        s.current_turn = opponent(s.current_turn)

        for p in s.pieces:
            if p["mountStunTurns"] > 0:
                p["mountStunTurns"] -= 1

        for p in s.pieces:
            if p["owner"] == s.current_turn:
                p["hasMoved"] = False
                p["actionType"] = None

        if self._is_game_over():
            s.is_game_over = True
            a_alive = any(p["owner"] == "PLAYER_A" for p in s.pieces)
            s.winner = "PLAYER_A" if a_alive else "PLAYER_B"
            return True

        if not self._has_legal_actions():
            return self._switch_turn(depth + 1)

        return False

    # ──────── initialisation ────────

    def _positions_in_cols(self, x0, x1):
        return [(x, y) for x in range(x0, x1 + 1) for y in range(BOARD_H)]

    def _pick(self, pool, n):
        self.rand.shuffle(pool)
        return pool[:n]

    def _generate_towns(self, col_start, col_end):
        n = 9 + self.rand.randint(0, 2)
        pool = self._positions_in_cols(col_start, col_end)
        self.rand.shuffle(pool)
        towns = []
        for pos in pool:
            if len(towns) >= n:
                break
            if not any(is_adjacent(pos[0], pos[1], t[0], t[1]) for t in towns):
                towns.append(pos)
        return towns

    def _generate_mountains(self, col_start, col_end):
        n = 20 + self.rand.randint(0, 5)
        pool = self._positions_in_cols(col_start, col_end)
        self.rand.shuffle(pool)
        return pool[:n]

    def _init_pieces(self):
        pieces = []

        # ── PLAYER_A ──
        hq_pos = self._pick(self._positions_in_cols(0, 1), 1)[0]
        pieces.append(make_piece("A-总部", "PLAYER_A", "PLAYER_HQ", hq_pos[0], hq_pos[1]))

        army_pos = self._pick(self._positions_in_cols(2, 3), 3)
        pieces.append(make_piece("A-1军", "PLAYER_A", "ARMY_HQ", army_pos[0][0], army_pos[0][1], "A-总部"))
        pieces.append(make_piece("A-2军", "PLAYER_A", "ARMY_HQ", army_pos[1][0], army_pos[1][1], "A-总部"))
        pieces.append(make_piece("A-3军", "PLAYER_A", "ARMY_HQ", army_pos[2][0], army_pos[2][1], "A-总部"))

        front = []
        front.append(make_piece("A-坦克1旅", "PLAYER_A", "TANK_BRIGADE", 0, 0, "A-1军"))
        front.append(make_piece("A-炮兵1团", "PLAYER_A", "ARTILLERY_REGIMENT", 0, 0, "A-1军"))
        front.append(make_piece("A-步兵1师", "PLAYER_A", "DIVISION", 0, 0, "A-1军"))
        front.append(make_piece("A-步兵2师", "PLAYER_A", "DIVISION", 0, 0, "A-1军"))
        front.append(make_piece("A-步兵3师", "PLAYER_A", "DIVISION", 0, 0, "A-1军"))
        front.append(make_piece("A-坦克2旅", "PLAYER_A", "TANK_BRIGADE", 0, 0, "A-2军"))
        front.append(make_piece("A-炮兵2团", "PLAYER_A", "ARTILLERY_REGIMENT", 0, 0, "A-2军"))
        front.append(make_piece("A-步兵4师", "PLAYER_A", "DIVISION", 0, 0, "A-2军"))
        front.append(make_piece("A-步兵5师", "PLAYER_A", "DIVISION", 0, 0, "A-2军"))
        front.append(make_piece("A-步兵6师", "PLAYER_A", "DIVISION", 0, 0, "A-2军"))
        front.append(make_piece("A-坦克3旅", "PLAYER_A", "TANK_BRIGADE", 0, 0, "A-3军"))
        front.append(make_piece("A-炮兵3团", "PLAYER_A", "ARTILLERY_REGIMENT", 0, 0, "A-3军"))
        front.append(make_piece("A-步兵7师", "PLAYER_A", "DIVISION", 0, 0, "A-3军"))
        front.append(make_piece("A-步兵8师", "PLAYER_A", "DIVISION", 0, 0, "A-3军"))
        front.append(make_piece("A-步兵9师", "PLAYER_A", "DIVISION", 0, 0, "A-3军"))

        fpos = self._pick(self._positions_in_cols(4, 10), len(front))
        for i, (fx, fy) in enumerate(fpos):
            front[i]["pos"]["x"] = fx
            front[i]["pos"]["y"] = fy
        pieces.extend(front)

        # ── PLAYER_B ──
        hq_pos = self._pick(self._positions_in_cols(24, 25), 1)[0]
        pieces.append(make_piece("B-总部", "PLAYER_B", "PLAYER_HQ", hq_pos[0], hq_pos[1]))

        army_pos = self._pick(self._positions_in_cols(22, 23), 3)
        pieces.append(make_piece("B-1军", "PLAYER_B", "ARMY_HQ", army_pos[0][0], army_pos[0][1], "B-总部"))
        pieces.append(make_piece("B-2军", "PLAYER_B", "ARMY_HQ", army_pos[1][0], army_pos[1][1], "B-总部"))
        pieces.append(make_piece("B-3军", "PLAYER_B", "ARMY_HQ", army_pos[2][0], army_pos[2][1], "B-总部"))

        front = []
        front.append(make_piece("B-坦克1旅", "PLAYER_B", "TANK_BRIGADE", 0, 0, "B-1军"))
        front.append(make_piece("B-炮兵1团", "PLAYER_B", "ARTILLERY_REGIMENT", 0, 0, "B-1军"))
        front.append(make_piece("B-步兵1师", "PLAYER_B", "DIVISION", 0, 0, "B-1军"))
        front.append(make_piece("B-步兵2师", "PLAYER_B", "DIVISION", 0, 0, "B-1军"))
        front.append(make_piece("B-步兵3师", "PLAYER_B", "DIVISION", 0, 0, "B-1军"))
        front.append(make_piece("B-坦克2旅", "PLAYER_B", "TANK_BRIGADE", 0, 0, "B-2军"))
        front.append(make_piece("B-炮兵2团", "PLAYER_B", "ARTILLERY_REGIMENT", 0, 0, "B-2军"))
        front.append(make_piece("B-步兵4师", "PLAYER_B", "DIVISION", 0, 0, "B-2军"))
        front.append(make_piece("B-步兵5师", "PLAYER_B", "DIVISION", 0, 0, "B-2军"))
        front.append(make_piece("B-步兵6师", "PLAYER_B", "DIVISION", 0, 0, "B-2军"))
        front.append(make_piece("B-坦克3旅", "PLAYER_B", "TANK_BRIGADE", 0, 0, "B-3军"))
        front.append(make_piece("B-炮兵3团", "PLAYER_B", "ARTILLERY_REGIMENT", 0, 0, "B-3军"))
        front.append(make_piece("B-步兵7师", "PLAYER_B", "DIVISION", 0, 0, "B-3军"))
        front.append(make_piece("B-步兵8师", "PLAYER_B", "DIVISION", 0, 0, "B-3军"))
        front.append(make_piece("B-步兵9师", "PLAYER_B", "DIVISION", 0, 0, "B-3军"))

        fpos = self._pick(self._positions_in_cols(15, 21), len(front))
        for i, (fx, fy) in enumerate(fpos):
            front[i]["pos"]["x"] = fx
            front[i]["pos"]["y"] = fy
        pieces.extend(front)

        return pieces

    # ──────── perturbation ────────
    def _perturb_positions(self, pieces, strength):
        for p in pieces:
            if self.rand.random() >= strength:
                continue
            sx, sy = p["pos"]["x"], p["pos"]["y"]
            mr = p["moveRange"]
            candidates = []
            for y in range(max(0, sy - mr), min(BOARD_H, sy + mr + 1)):
                for x in range(max(0, sx - mr), min(BOARD_W, sx + mr + 1)):
                    if x == sx and y == sy:
                        continue
                    d = hex_distance(sx, sy, x, y)
                    if d > mr:
                        continue
                    ok = True
                    for other in pieces:
                        if other["pos"]["x"] == x and other["pos"]["y"] == y:
                            if other["owner"] != p["owner"]:
                                ok = False
                                break
                    if not ok:
                        continue
                    friendlies = [o for o in pieces
                                  if o["pos"]["x"] == x and o["pos"]["y"] == y
                                  and o["owner"] == p["owner"]]
                    if len(friendlies) >= MAX_STACK:
                        continue
                    candidates.append((x, y))
            if candidates:
                nx, ny = self.rand.choice(candidates)
                p["pos"]["x"] = nx
                p["pos"]["y"] = ny

    def _perturb_terrain(self, state, strength):
        town_set = set(state.towns)
        mtn_set = set(state.mountains)
        dirty = set()
        for p in state.pieces:
            xy = (p["pos"]["x"], p["pos"]["y"])
            if xy in dirty:
                continue
            if self.rand.random() >= strength:
                continue
            is_town = xy in town_set
            is_mtn = xy in mtn_set
            r = self.rand.random()
            if is_town and is_mtn:
                if r < 0.33:
                    mtn_set.discard(xy)
                elif r < 0.66:
                    town_set.discard(xy)
                else:
                    town_set.discard(xy)
                    mtn_set.discard(xy)
            elif is_town:
                if r < 0.5:
                    town_set.discard(xy)
                    mtn_set.add(xy)
                else:
                    town_set.discard(xy)
            elif is_mtn:
                if r < 0.5:
                    mtn_set.discard(xy)
                    town_set.add(xy)
                else:
                    mtn_set.discard(xy)
            else:
                if r < 0.33:
                    town_set.add(xy)
                elif r < 0.66:
                    mtn_set.add(xy)
            dirty.add(xy)
        state.towns = list(town_set)
        state.mountains = list(mtn_set)
