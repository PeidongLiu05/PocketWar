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
    "turn_waste_penalty": -10.0,

    "ATTACK_DAMAGE_COEFF_WARMUP": 0.05,
    "ATTACK_DAMAGE_COEFF_SELFPLAY": 0.03,
    "FORWARD_STEP_WARMUP": 10.0,
    "FORWARD_STEP_SELFPLAY": 5.0,
    "FORWARD_STEP_ENEMY_HALF": 2.5,
    "BACKWARD_STEP": -10.0,
    "PARALLEL_STEP": -3.0,
    "IDLE_PENALTY_WARMUP": -5.0,
    "IDLE_PENALTY_SELFPLAY": -2.0,
    "FIRST_ENTER_ENEMY_HALF": 20.0,
    "ENEMY_HALF_SURVIVAL": 2.0,
    "LOW_HP_FORWARD_PENALTY": -5.0,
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


def compute_damage_dealt(prev_snap, curr_snap, my_player):
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    total_damage = 0.0
    for pid, p in curr_snap.items():
        if p["owner"] != enemy_player:
            continue
        prev_hp = prev_snap.get(pid, {}).get("hp", p["hp"])
        if prev_hp > p["hp"]:
            total_damage += prev_hp - p["hp"]
    return total_damage


def get_movement_reward(prev_p, curr_p, phase, is_in_enemy_half_after):
    old_x, old_y = prev_p["pos"]
    new_x, new_y = curr_p["pos"]
    dx = new_x - old_x
    dy = abs(new_y - old_y)

    reward = 0.0

    if dx > 0:
        if phase == "warmup":
            reward = REWARD["FORWARD_STEP_WARMUP"] * dx
        else:
            if is_in_enemy_half_after:
                reward = REWARD["FORWARD_STEP_ENEMY_HALF"] * dx
            else:
                reward = REWARD["FORWARD_STEP_SELFPLAY"] * dx
    elif dx < 0:
        reward = REWARD["BACKWARD_STEP"] * abs(dx)
    else:
        if dy > 0:
            reward = REWARD["PARALLEL_STEP"] * dy

    return reward


def calculate_warmup_reward(
    prev_snap,
    curr_snap,
    terrain_lookup,
    my_player,
    done,
    winner,
    current_turn_actions,
    crossed_midline_set,
    has_waste,
    env=None,
):
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    reward = 0.0

    if done:
        if winner == my_player:
            reward += REWARD["win"]
        elif winner == enemy_player:
            reward -= REWARD["win"]

    my_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == my_player}
    my_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == my_player}
    enemy_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == enemy_player}
    enemy_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == enemy_player}

    for pid in enemy_prev_ids - enemy_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward += KILL_REWARDS[cat]

    for pid in my_prev_ids - my_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward -= KILL_REWARDS[cat]

    total_damage = compute_damage_dealt(prev_snap, curr_snap, my_player)
    reward += total_damage * REWARD["ATTACK_DAMAGE_COEFF_WARMUP"]

    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue

        is_in_enemy_half = curr_p["pos"][0] >= MIDLINE_X
        reward += get_movement_reward(prev_p, curr_p, "warmup", is_in_enemy_half)

        if prev_p["pos"][0] < MIDLINE_X <= curr_p["pos"][0]:
            if pid not in crossed_midline_set:
                reward += REWARD["FIRST_ENTER_ENEMY_HALF"]
                crossed_midline_set.add(pid)

    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue
        terrain = terrain_lookup.get(curr_p["pos"], "plain")
        if terrain == "town":
            reward += REWARD["enter_town"]
        elif terrain == "mountain":
            reward += REWARD["enter_mountain"]

    for pid in my_curr_ids:
        terrain = terrain_lookup.get(curr_snap[pid]["pos"], "plain")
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

    if env is not None:
        for piece in env.state_data.get("pieces", []):
            if piece["owner"] == my_player and piece.get("actionType") is None and piece.get("mountStunTurns", 0) == 0:
                reward += REWARD["IDLE_PENALTY_WARMUP"]

    if has_waste:
        reward += REWARD["turn_waste_penalty"]

    return reward


def calculate_selfplay_reward(
    prev_snap,
    curr_snap,
    terrain_lookup,
    my_player,
    done,
    winner,
    current_turn_actions,
    crossed_midline_set,
    has_waste,
    env=None,
):
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    reward = 0.0

    if done:
        if winner == my_player:
            reward += REWARD["win"]
        elif winner == enemy_player:
            reward -= REWARD["win"]

    my_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == my_player}
    my_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == my_player}
    enemy_prev_ids = {pid for pid, p in prev_snap.items() if p["owner"] == enemy_player}
    enemy_curr_ids = {pid for pid, p in curr_snap.items() if p["owner"] == enemy_player}

    for pid in enemy_prev_ids - enemy_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward += KILL_REWARDS[cat]

    for pid in my_prev_ids - my_curr_ids:
        cat = PIECE_TYPE_CATEGORY.get(prev_snap[pid]["type"], "infantry")
        reward -= KILL_REWARDS[cat]

    total_damage = compute_damage_dealt(prev_snap, curr_snap, my_player)
    reward += total_damage * REWARD["ATTACK_DAMAGE_COEFF_SELFPLAY"]

    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue

        is_in_enemy_half = curr_p["pos"][0] >= MIDLINE_X
        reward += get_movement_reward(prev_p, curr_p, "selfplay", is_in_enemy_half)

        if curr_p["pos"][0] > prev_p["pos"][0] and is_in_enemy_half and curr_p["hp"] / curr_p["maxHp"] < 0.3:
            reward += REWARD["LOW_HP_FORWARD_PENALTY"]

        if prev_p["pos"][0] < MIDLINE_X <= curr_p["pos"][0]:
            if pid not in crossed_midline_set:
                reward += REWARD["FIRST_ENTER_ENEMY_HALF"]
                crossed_midline_set.add(pid)

    for pid in my_curr_ids:
        if curr_snap[pid]["pos"][0] >= MIDLINE_X:
            reward += REWARD["ENEMY_HALF_SURVIVAL"]

    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue
        terrain = terrain_lookup.get(curr_p["pos"], "plain")
        if terrain == "town":
            reward += REWARD["enter_town"]
        elif terrain == "mountain":
            reward += REWARD["enter_mountain"]

    for pid in my_curr_ids:
        terrain = terrain_lookup.get(curr_snap[pid]["pos"], "plain")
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

    if env is not None:
        for piece in env.state_data.get("pieces", []):
            if piece["owner"] == my_player and piece.get("actionType") is None and piece.get("mountStunTurns", 0) == 0:
                reward += REWARD["IDLE_PENALTY_SELFPLAY"]

    if has_waste:
        reward += REWARD["turn_waste_penalty"]

    return reward
