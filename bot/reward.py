BOARD_W = 26
BOARD_H = 16
MIDLINE_X = BOARD_W // 2

REWARD = {
    "win": 1000.0,
    "kill_player_hq": 500.0,
    "kill_army_hq": 200.0,
    "kill_tank": 80.0,
    "kill_artillery": 60.0,
    "kill_infantry": 40.0,
    "enter_town": 20.0,
    "enter_mountain": 10.0,
    "cross_midline": 30.0,
    "per_survivor": 1.0,
    "full_stack": 5.0,
    "occupy_town": 5.0,
    "artillery_ranged": 10.0,
    "turn_waste_penalty": -10.0,
}

PIECE_TYPE_CATEGORY = {
    "DIVISION": "infantry",
    "TANK_BRIGADE": "tank",
    "ARTILLERY_REGIMENT": "artillery",
    "ARMY_HQ": "army_hq",
    "PLAYER_HQ": "player_hq",
}

KILL_REWARDS = {
    "player_hq": REWARD["kill_player_hq"],
    "army_hq": REWARD["kill_army_hq"],
    "tank": REWARD["kill_tank"],
    "artillery": REWARD["kill_artillery"],
    "infantry": REWARD["kill_infantry"],
}


def build_terrain_lookup(towns, mountains):
    lookup = {}
    for t in towns:
        lookup[(t["x"], t["y"])] = "town"
    for m in mountains:
        xy = (m["x"], m["y"])
        if xy in lookup:
            lookup[xy] = "town"
        else:
            lookup[xy] = "mountain"
    return lookup


def snap_pieces(pieces_api):
    return {
        p["id"]: {
            "hp": p["hp"],
            "maxHp": p["maxHp"],
            "pos": (p["pos"]["x"], p["pos"]["y"]),
            "owner": p["owner"],
            "type": p["type"],
        }
        for p in pieces_api
    }


def calculate_reward(
    prev_snap,
    curr_snap,
    terrain_lookup,
    my_player,
    done,
    winner,
    current_turn_actions,
    crossed_midline_set,
    has_waste=False,
):
    reward = 0.0
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"

    if done:
        if winner == my_player:
            reward += REWARD["win"]
        elif winner == enemy_player:
            reward -= REWARD["win"]

    my_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == my_player}
    enemy_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == enemy_player}
    my_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == my_player}
    enemy_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == enemy_player}

    destroyed_enemy = enemy_prev_ids - enemy_curr_ids
    destroyed_my = my_prev_ids - my_curr_ids

    for pid in destroyed_enemy:
        category = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward += KILL_REWARDS.get(category, REWARD["kill_infantry"])

    for pid in destroyed_my:
        category = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward -= KILL_REWARDS.get(category, REWARD["kill_infantry"])

    for pid in enemy_curr_ids:
        prev_hp = prev_snap[pid]["hp"]
        curr_hp = curr_snap[pid]["hp"]
        if curr_hp < prev_hp:
            reward += (prev_hp - curr_hp) / 100.0

    for pid in my_curr_ids:
        prev_hp = prev_snap[pid]["hp"]
        curr_hp = curr_snap[pid]["hp"]
        if curr_hp < prev_hp:
            reward -= (prev_hp - curr_hp) / 100.0

    for pid in my_curr_ids:
        p = curr_snap[pid]
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue

        old_pos = prev_p["pos"]
        new_pos = p["pos"]
        if old_pos == new_pos:
            continue

        terrain = terrain_lookup.get(new_pos, "plain")
        if terrain == "town":
            reward += REWARD["enter_town"]
        elif terrain == "mountain":
            reward += REWARD["enter_mountain"]

        if old_pos[0] <= MIDLINE_X and new_pos[0] > MIDLINE_X:
            if pid not in crossed_midline_set:
                reward += REWARD["cross_midline"]
                crossed_midline_set.add(pid)

    for pid in my_curr_ids:
        pos = curr_snap[pid]["pos"]
        terrain = terrain_lookup.get(pos, "plain")
        if terrain == "town":
            reward += REWARD["occupy_town"]

    stack_counts = {}
    for pid, p in curr_snap.items():
        if p["owner"] == my_player:
            pos = p["pos"]
            stack_counts[pos] = stack_counts.get(pos, 0) + 1
    for count in stack_counts.values():
        if count >= 3:
            reward += REWARD["full_stack"]

    reward += len(my_curr_ids) * REWARD["per_survivor"]

    for action_info in current_turn_actions:
        if (
            action_info.get("type") == "ATTACK"
            and action_info.get("attacker_type") == "ARTILLERY_REGIMENT"
            and action_info.get("distance", 0) >= 2
        ):
            reward += REWARD["artillery_ranged"]

    if has_waste:
        reward += REWARD["turn_waste_penalty"]

    return reward


ENEMY_HALF_X = 12
HP_THRESHOLD = 0.3


def warmup_reward(prev_snap, curr_snap, env, my_player, midline_set):
    """
    Warmup-phase reward combining existing kill/terrain/survivor rewards with
    movement-direction and enemy-half rewards per reward_append.md.
    """
    terrain_lookup = build_terrain_lookup(
        env.state_data.get("towns", []),
        env.state_data.get("mountains", []),
    )
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"

    my_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == my_player}
    enemy_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == enemy_player}
    my_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == my_player}
    enemy_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == enemy_player}

    reward = 0.0

    # Win / loss
    if env.done:
        if env.winner == my_player:
            reward += REWARD["win"]
        elif env.winner == enemy_player:
            reward -= REWARD["win"]

    # Kill rewards
    for pid in enemy_prev_ids - enemy_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward += KILL_REWARDS[cat]
    for pid in my_prev_ids - my_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward -= KILL_REWARDS[cat]

    # HP damage
    for pid in enemy_curr_ids:
        dh = prev_snap[pid]["hp"] - curr_snap[pid]["hp"]
        if dh > 0:
            reward += dh / 100.0
    for pid in my_curr_ids:
        dh = prev_snap[pid]["hp"] - curr_snap[pid]["hp"]
        if dh > 0:
            reward -= dh / 100.0

    # Movement direction + enemy half rewards
    for pid in my_curr_ids:
        p = curr_snap[pid]
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        old_pos = prev_p["pos"]
        new_pos = p["pos"]
        if old_pos == new_pos:
            continue

        dx = new_pos[0] - old_pos[0]
        in_enemy_half_before = old_pos[0] >= ENEMY_HALF_X

        if dx > 0:
            step_r = 2.5 if in_enemy_half_before else 5.0
            reward += step_r * dx
            if in_enemy_half_before and p["hp"] / p["maxHp"] < HP_THRESHOLD:
                reward -= 5.0
        elif dx < 0:
            reward -= 10.0 * abs(dx)
        else:
            dy = abs(new_pos[1] - old_pos[1])
            if dy > 0:
                reward -= 3.0 * dy

        # First entry into enemy half
        if old_pos[0] < ENEMY_HALF_X <= new_pos[0] and pid not in midline_set:
            reward += 20.0
            midline_set.add(pid)

    # Enemy half survival (end of turn)
    for pid in my_curr_ids:
        if curr_snap[pid]["pos"][0] >= ENEMY_HALF_X:
            reward += 2.0

    # Terrain entry rewards
    for pid in my_curr_ids:
        p = curr_snap[pid]
        prev_p = prev_snap.get(pid)
        if prev_p is None or prev_p["pos"] == p["pos"]:
            continue
        t = terrain_lookup.get(p["pos"], "plain")
        if t == "town":
            reward += REWARD["enter_town"]
        elif t == "mountain":
            reward += REWARD["enter_mountain"]

    # Occupy town
    for pid in my_curr_ids:
        t = terrain_lookup.get(curr_snap[pid]["pos"], "plain")
        if t == "town":
            reward += REWARD["occupy_town"]

    # Stack bonus
    sc = {}
    for pid, p in curr_snap.items():
        if p["owner"] == my_player:
            pos = p["pos"]
            sc[pos] = sc.get(pos, 0) + 1
    for c in sc.values():
        if c >= 3:
            reward += REWARD["full_stack"]

    # Survivor bonus
    reward += len(my_curr_ids) * REWARD["per_survivor"]

    # Artillery ranged bonus
    for a in env.turn_actions:
        if (a.get("type") == "ATTACK"
                and a.get("attacker_type") == "ARTILLERY_REGIMENT"
                and a.get("distance", 0) >= 2):
            reward += REWARD["artillery_ranged"]

    # Waste penalty
    remaining = [s for s in env.legal_action_strs
                 if s != "END_TURN:" and not s.startswith("END_TURN")]
    if remaining:
        reward += REWARD["turn_waste_penalty"]

    # Idle piece penalty
    for piece in env.state_data["pieces"]:
        if (piece["owner"] == my_player
                and piece.get("actionType") is None
                and piece.get("mountStunTurns", 0) == 0):
            reward -= 2.0

    return reward
