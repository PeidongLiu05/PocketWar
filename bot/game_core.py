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

DEBUFF_ARMY = 0.6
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
                p["mountStunTurns"] = 2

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
                        if len(targets) == 0:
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

            # Damage priority: non-HQ(1) → ARMY_HQ(2) → PLAYER_HQ(3)
            def dmg_priority(t):
                if t["type"] == "PLAYER_HQ":
                    return 3
                if t["type"] == "ARMY_HQ":
                    return 2
                return 1

            min_prio = min(dmg_priority(t) for t in targets)
            eligible = [t for t in targets if dmg_priority(t) == min_prio]

            atk_a = self._effective_atk(piece)
            atk_per_target = round(atk_a / len(eligible))

            target_ids = []
            for t in eligible:
                def_b = self._effective_def(t)
                base_dmg = atk_per_target * (atk_per_target / (atk_per_target + def_b))
                dmg = max(round(base_dmg), DAMAGE_MIN)
                new_hp = round(t["hp"] - dmg)
                if new_hp <= 0:
                    if t["isHeadquarters"]:
                        self.state.destroyed_hq.add(t["id"])
                    self.state.pieces.remove(t)
                else:
                    t["hp"] = new_hp
                target_ids.append(t["id"])

            piece["hasMoved"] = True
            piece["actionType"] = "ATTACK"
            self.state.last_turn_attacks.append({
                "attackerId": piece["id"],
                "targetIds": target_ids,
            })

            if self._is_game_over():
                self.state.is_game_over = True
                self.state.winner = self.state.current_turn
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
        return m

    def _effective_atk(self, piece):
        return round(piece["atk"] * self._debuff_mult(piece) * self._terrain_mult(piece))

    def _effective_def(self, piece):
        return round(piece["def"] * self._debuff_mult(piece) * self._terrain_mult(piece))

    def _is_game_over(self):
        a = any(p["owner"] == "PLAYER_A" for p in self.state.pieces)
        b = any(p["owner"] == "PLAYER_B" for p in self.state.pieces)
        a_hq_dead = "A-总部" in self.state.destroyed_hq
        b_hq_dead = "B-总部" in self.state.destroyed_hq
        return not a or not b or a_hq_dead or b_hq_dead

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
                        if len(self._pieces_at(x, y)) == 0:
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
            b_alive = any(p["owner"] == "PLAYER_B" for p in s.pieces)
            if "A-总部" in s.destroyed_hq or not a_alive:
                s.winner = "PLAYER_B"
            elif "B-总部" in s.destroyed_hq or not b_alive:
                s.winner = "PLAYER_A"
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
        occupied = set()

        # ── PLAYER_A (蓝方 / 左) ──
        a_hq_xy = self._pick(self._positions_in_cols(1, 3), 1)[0]
        pieces.append(make_piece("A-总部", "PLAYER_A", "PLAYER_HQ", a_hq_xy[0], a_hq_xy[1]))
        occupied.add(a_hq_xy)

        # 随机选择右边上下分界：7/9, 8/8, 9/7
        upper_rows = 7 + self.rand.randint(0, 2)

        a_army_hq_ids = ["A-1军", "A-2军", "A-3军"]
        a_army_unit_ids = [
            ["A-坦克1旅", "A-炮兵1团", "A-步兵1师", "A-步兵2师", "A-步兵3师"],
            ["A-坦克2旅", "A-炮兵2团", "A-步兵4师", "A-步兵5师", "A-步兵6师"],
            ["A-坦克3旅", "A-炮兵3团", "A-步兵7师", "A-步兵8师", "A-步兵9师"],
        ]

        # 左区域 (col 2-6, row 3-12)
        pieces.extend(self._place_in_zone(occupied,
            a_army_hq_ids[0], "A-总部", "PLAYER_A", a_army_unit_ids[0],
            2, 6, 3, 12, 2, 11))

        # 右上半区域 (col 7-11, row 0 ~ upper_rows-1)
        pieces.extend(self._place_in_zone(occupied,
            a_army_hq_ids[1], "A-总部", "PLAYER_A", a_army_unit_ids[1],
            7, 11, 0, upper_rows - 1, 2, 11))

        # 右下半区域 (col 7-11, row upper_rows ~ 15)
        pieces.extend(self._place_in_zone(occupied,
            a_army_hq_ids[2], "A-总部", "PLAYER_A", a_army_unit_ids[2],
            7, 11, upper_rows, BOARD_H - 1, 2, 11))

        # ── PLAYER_B (红方 / 右) ──
        b_hq_xy = self._pick(self._positions_in_cols(22, 24), 1)[0]
        pieces.append(make_piece("B-总部", "PLAYER_B", "PLAYER_HQ", b_hq_xy[0], b_hq_xy[1]))
        occupied.add(b_hq_xy)

        b_army_hq_ids = ["B-1军", "B-2军", "B-3军"]
        b_army_unit_ids = [
            ["B-坦克1旅", "B-炮兵1团", "B-步兵1师", "B-步兵2师", "B-步兵3师"],
            ["B-坦克2旅", "B-炮兵2团", "B-步兵4师", "B-步兵5师", "B-步兵6师"],
            ["B-坦克3旅", "B-炮兵3团", "B-步兵7师", "B-步兵8师", "B-步兵9师"],
        ]

        # 右区域 (col 19-23, row 3-12) — 镜像蓝方左区域
        pieces.extend(self._place_in_zone(occupied,
            b_army_hq_ids[0], "B-总部", "PLAYER_B", b_army_unit_ids[0],
            19, 23, 3, 12, 14, 23))

        # 左上半区域 (col 14-18, row 0 ~ upper_rows-1)
        pieces.extend(self._place_in_zone(occupied,
            b_army_hq_ids[1], "B-总部", "PLAYER_B", b_army_unit_ids[1],
            14, 18, 0, upper_rows - 1, 14, 23))

        # 左下半区域 (col 14-18, row upper_rows ~ 15)
        pieces.extend(self._place_in_zone(occupied,
            b_army_hq_ids[2], "B-总部", "PLAYER_B", b_army_unit_ids[2],
            14, 18, upper_rows, BOARD_H - 1, 14, 23))

        return pieces

    def _place_in_zone(self, occupied,
                       army_hq_id, player_hq_id, player,
                       unit_ids, zone_x_min, zone_x_max,
                       zone_y_min, zone_y_max, side_x_min, side_x_max):
        radius = 4
        army_unit_types = ["TANK_BRIGADE", "ARTILLERY_REGIMENT",
                           "DIVISION", "DIVISION", "DIVISION"]

        # 军部内部区域：从各方向向里缩 2 格（含军之间交界）
        hq_x_min = zone_x_min + 2
        hq_x_max = zone_x_max - 2
        hq_y_min = zone_y_min + 2
        hq_y_max = zone_y_max - 2

        # 中心选在内部区域内，确保军部（距离≤2）一定落在内部区域
        cx = hq_x_min + self.rand.randint(0, hq_x_max - hq_x_min)
        cy = hq_y_min + self.rand.randint(0, hq_y_max - hq_y_min)

        hq_candidates = []
        all_candidates = []
        for y in range(BOARD_H):
            for x in range(BOARD_W):
                if x < side_x_min or x > side_x_max:
                    continue
                if (x, y) in occupied:
                    continue
                d = hex_distance(cx, cy, x, y)
                if d <= radius:
                    all_candidates.append((x, y))
                    # 不在圈层最外两圈，且不在区域/交界边缘两格内
                    if d <= radius - 2 and hq_x_min <= x <= hq_x_max and hq_y_min <= y <= hq_y_max:
                        hq_candidates.append((x, y))

        # 军部从内部区域随机选择
        hq_xy = hq_candidates[self.rand.randint(0, len(hq_candidates) - 1)]
        army_pieces = []
        army_pieces.append(make_piece(army_hq_id, player, "ARMY_HQ",
                                      hq_xy[0], hq_xy[1], player_hq_id))
        occupied.add(hq_xy)
        all_candidates = [c for c in all_candidates if c != hq_xy]

        # 其余单位随机分布在半径内
        self.rand.shuffle(all_candidates)
        for i, uid in enumerate(unit_ids):
            ux, uy = all_candidates[i]
            army_pieces.append(make_piece(uid, player, army_unit_types[i],
                                          ux, uy, army_hq_id))
            occupied.add((ux, uy))

        return army_pieces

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
