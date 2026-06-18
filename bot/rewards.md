# 两阶段奖励函数设计（攻击奖励与伤害挂钩）

## 背景
您正在为兵棋推演游戏训练强化学习智能体，分为两个阶段：
- **预热阶段（Warmup）**：对手静止，每轮棋盘重置随机性逐渐增加。目标是让智能体学会基础操作（移动、攻击、占领），避免原地兜圈。
- **正式训练阶段（Self-play）**：智能体与自身历史策略对弈，需要平衡进攻与防守，学习复杂战术。

根据最新游戏规则（`rules.txt`）和已有奖励常量（`reward.py`），请设计两个阶段的奖励函数，**关键要求**：
- **攻击奖励与实际扣除的伤害值成正比**（而非固定值）。
- Warmup阶段加大前进奖励力度，减少无意义徘徊。
- 所有攻击动作均给予基于伤害的正奖励。

---

## 一、奖励常量定义

在现有 `REWARD` 字典中新增或调整以下常量：

```python
REWARD = {
    # ========== 基础常量（保持不变） ==========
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
    
    # ========== 新增 / 调整常量 ==========
    # 攻击奖励系数（伤害值 × 系数）
    "ATTACK_DAMAGE_COEFF_WARMUP": 0.05,      # 预热阶段：每1点伤害给0.05奖励
    "ATTACK_DAMAGE_COEFF_SELFPLAY": 0.03,    # 自博弈阶段：每1点伤害给0.03奖励
    
    # 移动方向奖励（分阶段）
    "FORWARD_STEP_WARMUP": 10.0,              # 预热阶段前进1格
    "FORWARD_STEP_SELFPLAY": 5.0,             # 自博弈阶段前进1格
    "FORWARD_STEP_ENEMY_HALF": 2.5,           # 在敌方半场内前进1格（仅自博弈）
    "BACKWARD_STEP": -10.0,                   # 后退每步惩罚（两阶段相同）
    "PARALLEL_STEP": -3.0,                    # 平行移动每步惩罚（两阶段相同）
    
    # 静止惩罚
    "IDLE_PENALTY_WARMUP": -5.0,              # 预热阶段：可行动但静止
    "IDLE_PENALTY_SELFPLAY": -2.0,            # 自博弈阶段：可行动但静止
    
    # 其他
    "FIRST_ENTER_ENEMY_HALF": 20.0,           # 首次进入敌方半场（额外）
    "ENEMY_HALF_SURVIVAL": 2.0,               # 在敌方半场存活（每回合）
    "LOW_HP_FORWARD_PENALTY": -5.0,           # 残血（<30%HP）在敌方半场前进
}
```

---

## 二、通用辅助函数

```python
def compute_damage_dealt(prev_snap, curr_snap, my_player):
    """
    计算本回合己方对所有敌方棋子造成的总伤害值。
    通过比较前后快照中敌方棋子的HP减少量累加。
    """
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    total_damage = 0.0
    for pid, p in curr_snap.items():
        if p["owner"] != enemy_player:
            continue
        prev_hp = prev_snap.get(pid, {}).get("hp", p["hp"])
        if prev_hp > p["hp"]:
            total_damage += (prev_hp - p["hp"])
    return total_damage


def get_movement_reward(prev_p, curr_p, phase, is_in_enemy_half_after):
    """
    计算移动方向奖励（分阶段）。
    """
    old_x, old_y = prev_p["pos"]
    new_x, new_y = curr_p["pos"]
    dx = new_x - old_x
    dy = abs(new_y - old_y)
    
    reward = 0.0
    
    if dx > 0:  # 前进
        if phase == "warmup":
            reward = REWARD["FORWARD_STEP_WARMUP"] * dx
        else:  # selfplay
            if is_in_enemy_half_after:
                reward = REWARD["FORWARD_STEP_ENEMY_HALF"] * dx
            else:
                reward = REWARD["FORWARD_STEP_SELFPLAY"] * dx
    elif dx < 0:  # 后退
        reward = REWARD["BACKWARD_STEP"] * abs(dx)
    else:  # 平行移动（x不变，仅y变化）
        if dy > 0:
            reward = REWARD["PARALLEL_STEP"] * dy
    
    return reward
```

---

## 三、两阶段奖励函数

### 3.1 预热阶段：`calculate_warmup_reward`

```python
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
    """
    预热阶段奖励函数：
    - 对手静止，重点是学习基础操作
    - 攻击奖励与伤害值成正比（系数 0.05）
    - 前进奖励力度大（10/步），严厉惩罚后退、平行、静止
    """
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    reward = 0.0

    # ===== 1. 终局奖励 =====
    if done:
        if winner == my_player:
            reward += REWARD["win"]
        elif winner == enemy_player:
            reward -= REWARD["win"]

    # ===== 2. 击杀奖励 =====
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

    # ===== 3. 攻击奖励（与伤害值成正比） =====
    total_damage = compute_damage_dealt(prev_snap, curr_snap, my_player)
    reward += total_damage * REWARD["ATTACK_DAMAGE_COEFF_WARMUP"]

    # ===== 4. 移动方向奖励（大力鼓励前进） =====
    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue
        
        is_in_enemy_half = curr_p["pos"][0] >= MIDLINE_X
        reward += get_movement_reward(prev_p, curr_p, "warmup", is_in_enemy_half)
        
        # 首次进入敌方半场
        if prev_p["pos"][0] < MIDLINE_X <= curr_p["pos"][0]:
            if pid not in crossed_midline_set:
                reward += REWARD["FIRST_ENTER_ENEMY_HALF"]
                crossed_midline_set.add(pid)

    # ===== 5. 地形奖励 =====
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

    # ===== 6. 占领城镇持续奖励 =====
    for pid in my_curr_ids:
        terrain = terrain_lookup.get(curr_snap[pid]["pos"], "plain")
        if terrain == "town":
            reward += REWARD["occupy_town"]

    # ===== 7. 堆叠奖励 =====
    stack_counts = {}
    for pid, p in curr_snap.items():
        if p["owner"] == my_player:
            pos = p["pos"]
            stack_counts[pos] = stack_counts.get(pos, 0) + 1
    for count in stack_counts.values():
        if count >= 3:
            reward += REWARD["full_stack"]

    # ===== 8. 存活奖励 =====
    reward += len(my_curr_ids) * REWARD["per_survivor"]

    # ===== 9. 静止惩罚（Warmup严厉） =====
    if env is not None:
        for piece in env.state_data.get("pieces", []):
            if (piece["owner"] == my_player and
                piece.get("actionType") is None and
                piece.get("mountStunTurns", 0) == 0):
                reward += REWARD["IDLE_PENALTY_WARMUP"]

    # ===== 10. 回合浪费惩罚 =====
    if has_waste:
        reward += REWARD["turn_waste_penalty"]

    return reward
```

### 3.2 自博弈阶段：`calculate_selfplay_reward`

```python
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
    """
    自博弈阶段奖励函数：
    - 平衡进攻与防守
    - 攻击奖励与伤害值成正比（系数 0.03）
    - 前进奖励适中，敌方半场进一步减半
    - 残血前进有额外惩罚
    - 敌方半场存活有持续奖励
    """
    enemy_player = "PLAYER_B" if my_player == "PLAYER_A" else "PLAYER_A"
    reward = 0.0

    # ===== 1. 终局奖励 =====
    if done:
        if winner == my_player:
            reward += REWARD["win"]
        elif winner == enemy_player:
            reward -= REWARD["win"]

    # ===== 2. 击杀奖励 =====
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

    # ===== 3. 攻击奖励（与伤害值成正比） =====
    total_damage = compute_damage_dealt(prev_snap, curr_snap, my_player)
    reward += total_damage * REWARD["ATTACK_DAMAGE_COEFF_SELFPLAY"]

    # ===== 4. 移动方向奖励（适度鼓励前进） =====
    for pid in my_curr_ids:
        prev_p = prev_snap.get(pid)
        if prev_p is None:
            continue
        curr_p = curr_snap[pid]
        if prev_p["pos"] == curr_p["pos"]:
            continue
        
        is_in_enemy_half = curr_p["pos"][0] >= MIDLINE_X
        reward += get_movement_reward(prev_p, curr_p, "selfplay", is_in_enemy_half)
        
        # 残血惩罚（仅在敌方半场前进时）
        if (curr_p["pos"][0] > prev_p["pos"][0] and 
            is_in_enemy_half and
            curr_p["hp"] / curr_p["maxHp"] < 0.3):
            reward += REWARD["LOW_HP_FORWARD_PENALTY"]
        
        # 首次进入敌方半场
        if prev_p["pos"][0] < MIDLINE_X <= curr_p["pos"][0]:
            if pid not in crossed_midline_set:
                reward += REWARD["FIRST_ENTER_ENEMY_HALF"]
                crossed_midline_set.add(pid)

    # ===== 5. 敌方半场存活奖励 =====
    for pid in my_curr_ids:
        if curr_snap[pid]["pos"][0] >= MIDLINE_X:
            reward += REWARD["ENEMY_HALF_SURVIVAL"]

    # ===== 6. 地形奖励 =====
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

    # ===== 7. 占领城镇持续奖励 =====
    for pid in my_curr_ids:
        terrain = terrain_lookup.get(curr_snap[pid]["pos"], "plain")
        if terrain == "town":
            reward += REWARD["occupy_town"]

    # ===== 8. 堆叠奖励 =====
    stack_counts = {}
    for pid, p in curr_snap.items():
        if p["owner"] == my_player:
            pos = p["pos"]
            stack_counts[pos] = stack_counts.get(pos, 0) + 1
    for count in stack_counts.values():
        if count >= 3:
            reward += REWARD["full_stack"]

    # ===== 9. 存活奖励 =====
    reward += len(my_curr_ids) * REWARD["per_survivor"]

    # ===== 10. 静止惩罚（自博弈温和） =====
    if env is not None:
        for piece in env.state_data.get("pieces", []):
            if (piece["owner"] == my_player and
                piece.get("actionType") is None and
                piece.get("mountStunTurns", 0) == 0):
                reward += REWARD["IDLE_PENALTY_SELFPLAY"]

    # ===== 11. 回合浪费惩罚 =====
    if has_waste:
        reward += REWARD["turn_waste_penalty"]

    return reward
```

---

## 四、训练循环集成示例

```python
# 在训练循环中根据阶段调用不同奖励函数
if phase == "warmup":
    reward = calculate_warmup_reward(
        prev_snap=prev_snap,
        curr_snap=curr_snap,
        terrain_lookup=terrain_lookup,
        my_player=my_player,
        done=done,
        winner=winner,
        current_turn_actions=current_turn_actions,
        crossed_midline_set=crossed_midline_set,
        has_waste=has_waste,
        env=env,
    )
elif phase == "selfplay":
    reward = calculate_selfplay_reward(
        prev_snap=prev_snap,
        curr_snap=curr_snap,
        terrain_lookup=terrain_lookup,
        my_player=my_player,
        done=done,
        winner=winner,
        current_turn_actions=current_turn_actions,
        crossed_midline_set=crossed_midline_set,
        has_waste=has_waste,
        env=env,
    )
```

---

## 五、设计说明与调整建议

| 奖励分量 | Warmup 设计思路 | Self-play 设计思路 |
|----------|----------------|-------------------|
| **攻击奖励** | 系数 0.05，鼓励积极交战 | 系数 0.03，平衡进攻与防守 |
| **前进奖励** | 10/步，强烈推进 | 5/步，敌方半场再减半 |
| **后退惩罚** | -10/步，严厉 | -10/步，保持 |
| **平行惩罚** | -3/步，防止横向徘徊 | -3/步，保持 |
| **静止惩罚** | -5/棋子，严厉 | -2/棋子，温和 |
| **残血惩罚** | 无（Warmup对手静止，风险低） | -5，防止无谓牺牲 |
| **敌方半场存活** | 无（鼓励快速推进） | +2/棋子/回合，鼓励稳扎稳打 |

**调整建议**：
- 若智能体过于冒进（频繁送死），增大 `LOW_HP_FORWARD_PENALTY` 或提高 `IDLE_PENALTY_SELFPLAY`。
- 若智能体过于保守（不敢进攻），提高 `ATTACK_DAMAGE_COEFF_SELFPLAY` 或 `FORWARD_STEP_SELFPLAY`。
- 若Warmup阶段前进奖励过大导致后期难以适应，可适当降低 `FORWARD_STEP_WARMUP`（如改为8）。