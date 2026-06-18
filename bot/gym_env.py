import requests
import numpy as np

from bot.actions import (
    piece_to_agents,
    build_action_mask,
    decode_action,
    build_action_request,
    legal_action_string,
    compute_legal_action_strs,
    NUM_AGENTS,
    ACTIONS_PER_AGENT,
)
from bot.state import build_state, hex_distance
from bot.reward import snap_pieces, build_terrain_lookup, calculate_warmup_reward, calculate_selfplay_reward
from bot.game_core import GameEngine


class PocketWarEnv:
    def __init__(self, base_url="http://localhost:8080", phase="warmup"):
        self.session = requests.Session()
        self.base_url = base_url.rstrip("/")
        self.phase = phase
        self.game_id = None
        self.state_data = None
        self.legal_action_strs = []
        self.current_player = None
        self.turn_actions = []
        self.crossed_midline_set = set()
        self.done = False
        self.winner = None

    def _init_from_state(self, data):
        self.state_data = data
        self.game_id = data["gameId"]
        self.current_player = data.get("currentTurn", "PLAYER_A")
        self.legal_action_strs = compute_legal_action_strs(data)
        self.crossed_midline_set.clear()
        self.done = data.get("gameOver", False)
        self.winner = data.get("winner")
        self.turn_actions = []
        state_tensor, action_mask, _ = self._rebuild()
        return state_tensor, action_mask

    def reset(self):
        resp = self.session.post(
            f"{self.base_url}/api/game/new",
            json={"mode": "human_vs_human"},
        )
        resp.raise_for_status()
        return self._init_from_state(resp.json())

    def reset_perturbed(self, strength=0.0, seed=None):
        body = {"mode": "human_vs_human", "strength": strength}
        if seed is not None:
            body["seed"] = seed
        resp = self.session.post(
            f"{self.base_url}/api/game/new",
            json=body,
        )
        resp.raise_for_status()
        return self._init_from_state(resp.json())

    def load_game(self, game_id: str):
        resp = self.session.get(
            f"{self.base_url}/api/game/{game_id}/state",
        )
        resp.raise_for_status()
        return self._init_from_state(resp.json())

    def refresh(self):
        return self.load_game(self.game_id)

    def find_active_game(self):
        resp = self.session.get(
            f"{self.base_url}/api/game/active",
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        game_id = data.get("gameId")
        if not game_id:
            return None
        return self.load_game(game_id)

    def step(self, actions):
        prev_snap = snap_pieces(self.state_data["pieces"])
        terrain_lookup = build_terrain_lookup(
            self.state_data.get("towns", []),
            self.state_data.get("mountains", []),
        )
        self.turn_actions.clear()

        agents = piece_to_agents(self.state_data["pieces"])
        _, moves_list, attacks_list = build_action_mask(agents, self.legal_action_strs)

        legal_set = set(self.legal_action_strs)

        for i in range(NUM_AGENTS):
            piece = agents[i]
            if piece is None or piece["owner"] != self.current_player:
                continue

            action_idx = int(actions[i])
            decoded = decode_action(i, action_idx, moves_list, attacks_list)
            if decoded is None:
                continue

            atype, tx, ty = decoded
            action_str = legal_action_string(atype, piece["id"], tx, ty)
            if action_str not in legal_set:
                continue

            req = build_action_request(atype, piece["id"], tx, ty)
            result = self._post_action(req)
            if result is None:
                continue

            self.state_data = result["newState"]
            self.legal_action_strs = result.get("legalActions", [])
            legal_set = set(self.legal_action_strs)

            if atype == "ATTACK":
                sx, sy = piece["pos"]["x"], piece["pos"]["y"]
                dist = hex_distance((sx, sy), (tx, ty))
                self.turn_actions.append({
                    "type": "ATTACK",
                    "attacker_id": piece["id"],
                    "attacker_type": piece["type"],
                    "target_x": tx,
                    "target_y": ty,
                    "distance": dist,
                })

        remaining_for_me = [
            s for s in legal_set
            if s != "END_TURN:" and not s.startswith("END_TURN")
        ]
        has_waste = len(remaining_for_me) > 0

        if not self.done:
            end_req = build_action_request("END_TURN", "", 0, 0)
            result = self._post_action(end_req)
            if result is not None:
                self.state_data = result["newState"]
                self.legal_action_strs = result.get("legalActions", [])

        curr_snap = snap_pieces(self.state_data["pieces"])

        if self.done:
            if self.phase == "warmup":
                reward = calculate_warmup_reward(
                    prev_snap, curr_snap, terrain_lookup,
                    self.current_player, True, self.winner,
                    self.turn_actions, self.crossed_midline_set,
                    has_waste, env=self,
                )
            else:
                reward = calculate_selfplay_reward(
                    prev_snap, curr_snap, terrain_lookup,
                    self.current_player, True, self.winner,
                    self.turn_actions, self.crossed_midline_set,
                    has_waste, env=self,
                )
            next_state, next_mask, _ = self._rebuild()
            return next_state, next_mask, reward, True, {"winner": self.winner}

        old_player = self.current_player
        self.current_player = self.state_data.get("currentTurn", self.current_player)

        if self.phase == "warmup":
            reward = calculate_warmup_reward(
                prev_snap, curr_snap, terrain_lookup,
                old_player, False, None,
                self.turn_actions, self.crossed_midline_set,
                has_waste, env=self,
            )
        else:
            reward = calculate_selfplay_reward(
                prev_snap, curr_snap, terrain_lookup,
                old_player, False, None,
                self.turn_actions, self.crossed_midline_set,
                has_waste, env=self,
            )

        next_state, next_mask, _ = self._rebuild()

        return next_state, next_mask, reward, False, {}

    def _post_action(self, req):
        resp = self.session.post(
            f"{self.base_url}/api/game/{self.game_id}/action",
            json=req,
        )
        if resp.status_code == 400:
            return None
        resp.raise_for_status()
        data = resp.json()
        new_state = data.get("newState")
        if new_state is None:
            new_state = data
        if new_state.get("gameOver", False):
            self.done = True
            self.winner = new_state.get("winner")
        return {
            "newState": new_state,
            "legalActions": data.get("legalActions", []),
        }

    def _rebuild(self):
        pieces = self.state_data["pieces"]
        towns = self.state_data.get("towns", [])
        mountains = self.state_data.get("mountains", [])

        enemy = "PLAYER_B" if self.current_player == "PLAYER_A" else "PLAYER_A"

        state_tensor = build_state(pieces, towns, mountains, self.current_player, enemy)

        agents = piece_to_agents(pieces)
        mask, moves_list, attacks_list = build_action_mask(agents, self.legal_action_strs)

        return state_tensor, mask, (moves_list, attacks_list)

    def render(self):
        pieces = self.state_data["pieces"]
        grid = [["." for _ in range(26)] for _ in range(16)]
        for p in pieces:
            x, y = p["pos"]["x"], p["pos"]["y"]
            owner = "A" if p["owner"] == "PLAYER_A" else "B"
            t = p["type"][0]
            grid[y][x] = f"{owner}{t}"
        for row in grid:
            print(" ".join(f"{c:>3}" for c in row))


class LocalPocketWarEnv:
    def __init__(self, seed=None, phase="warmup"):
        self.engine = GameEngine()
        self.seed = seed
        self.phase = phase
        self.game_id = None
        self.state_data = None
        self.legal_action_strs = []
        self.current_player = None
        self.turn_actions = []
        self.crossed_midline_set = set()
        self.done = False
        self.winner = None

    def _init_from_state(self, data):
        self.state_data = data
        self.game_id = data["gameId"]
        self.current_player = data.get("currentTurn", "PLAYER_A")
        self.legal_action_strs = self.engine.get_legal_actions()
        self.crossed_midline_set.clear()
        self.done = data.get("gameOver", False)
        self.winner = data.get("winner")
        self.turn_actions = []
        state_tensor, action_mask, _ = self._rebuild()
        return state_tensor, action_mask

    def reset(self):
        self.engine.new_game(seed=self.seed, strength=0.0)
        return self._init_from_state(self.engine.as_dict())

    def reset_perturbed(self, strength=0.0, seed=None):
        self.engine.new_game(seed=seed if seed is not None else self.seed, strength=strength)
        return self._init_from_state(self.engine.as_dict())

    def load_game(self, game_id):
        raise NotImplementedError("load_game not supported in local mode")

    def refresh(self):
        return self._init_from_state(self.engine.as_dict())

    def find_active_game(self):
        return None

    def step(self, actions):
        prev_snap = snap_pieces(self.state_data["pieces"])
        terrain_lookup = build_terrain_lookup(
            self.state_data.get("towns", []),
            self.state_data.get("mountains", []),
        )
        self.turn_actions.clear()

        agents = piece_to_agents(self.state_data["pieces"])
        _, moves_list, attacks_list = build_action_mask(agents, self.legal_action_strs)

        legal_set = set(self.legal_action_strs)

        for i in range(NUM_AGENTS):
            piece = agents[i]
            if piece is None or piece["owner"] != self.current_player:
                continue

            action_idx = int(actions[i])
            decoded = decode_action(i, action_idx, moves_list, attacks_list)
            if decoded is None:
                continue

            atype, tx, ty = decoded
            action_str = legal_action_string(atype, piece["id"], tx, ty)
            if action_str not in legal_set:
                continue

            req = build_action_request(atype, piece["id"], tx, ty)
            result = self._execute_action(req)
            if result is None:
                continue

            self.state_data = result["newState"]
            self.legal_action_strs = result.get("legalActions", [])
            legal_set = set(self.legal_action_strs)

            if atype == "ATTACK":
                sx, sy = piece["pos"]["x"], piece["pos"]["y"]
                dist = hex_distance((sx, sy), (tx, ty))
                self.turn_actions.append({
                    "type": "ATTACK",
                    "attacker_id": piece["id"],
                    "attacker_type": piece["type"],
                    "target_x": tx,
                    "target_y": ty,
                    "distance": dist,
                })

        remaining_for_me = [
            s for s in legal_set
            if s != "END_TURN:" and not s.startswith("END_TURN")
        ]
        has_waste = len(remaining_for_me) > 0

        if not self.done:
            end_req = build_action_request("END_TURN", "", 0, 0)
            result = self._execute_action(end_req)
            if result is not None:
                self.state_data = result["newState"]
                self.legal_action_strs = result.get("legalActions", [])

        curr_snap = snap_pieces(self.state_data["pieces"])

        if self.done:
            if self.phase == "warmup":
                reward = calculate_warmup_reward(
                    prev_snap, curr_snap, terrain_lookup,
                    self.current_player, True, self.winner,
                    self.turn_actions, self.crossed_midline_set,
                    has_waste, env=self,
                )
            else:
                reward = calculate_selfplay_reward(
                    prev_snap, curr_snap, terrain_lookup,
                    self.current_player, True, self.winner,
                    self.turn_actions, self.crossed_midline_set,
                    has_waste, env=self,
                )
            next_state, next_mask, _ = self._rebuild()
            return next_state, next_mask, reward, True, {"winner": self.winner}

        old_player = self.current_player
        self.current_player = self.state_data.get("currentTurn", self.current_player)

        if self.phase == "warmup":
            reward = calculate_warmup_reward(
                prev_snap, curr_snap, terrain_lookup,
                old_player, False, None,
                self.turn_actions, self.crossed_midline_set,
                has_waste, env=self,
            )
        else:
            reward = calculate_selfplay_reward(
                prev_snap, curr_snap, terrain_lookup,
                old_player, False, None,
                self.turn_actions, self.crossed_midline_set,
                has_waste, env=self,
            )

        next_state, next_mask, _ = self._rebuild()

        return next_state, next_mask, reward, False, {}

    def _execute_action(self, req):
        atype = req["actionType"]
        pid = req.get("pieceId", "")
        tx = req.get("toX", 0)
        ty = req.get("toY", 0)

        if atype == "END_TURN":
            action_str = "END_TURN:"
        else:
            action_str = f"{atype}:{pid}:{tx},{ty}"

        try:
            self.engine.execute_action(action_str)
        except ValueError:
            return None

        new_state = self.engine.as_dict()
        legal_strs = self.engine.get_legal_actions()

        if new_state.get("gameOver", False):
            self.done = True
            self.winner = new_state.get("winner")

        return {"newState": new_state, "legalActions": legal_strs}

    def _rebuild(self):
        pieces = self.state_data["pieces"]
        towns = self.state_data.get("towns", [])
        mountains = self.state_data.get("mountains", [])

        enemy = "PLAYER_B" if self.current_player == "PLAYER_A" else "PLAYER_A"

        state_tensor = build_state(pieces, towns, mountains, self.current_player, enemy)

        agents = piece_to_agents(pieces)
        mask, moves_list, attacks_list = build_action_mask(agents, self.legal_action_strs)

        return state_tensor, mask, (moves_list, attacks_list)

    def render(self):
        pieces = self.state_data["pieces"]
        grid = [["." for _ in range(26)] for _ in range(16)]
        for p in pieces:
            x, y = p["pos"]["x"], p["pos"]["y"]
            owner = "A" if p["owner"] == "PLAYER_A" else "B"
            t = p["type"][0]
            grid[y][x] = f"{owner}{t}"
        for row in grid:
            print(" ".join(f"{c:>3}" for c in row))


def make_env(http=False):
    if http:
        return PocketWarEnv()
    return LocalPocketWarEnv()
