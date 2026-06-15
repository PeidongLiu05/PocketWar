"""
调试脚本：在重置（棋子初始化）和每次行动后，自动输出相关张量。
用法：python -m bot.test_interactive
      python -m bot.test_interactive --game-id <UUID>
      python -m bot.test_interactive --local
      python -m bot.test_interactive --local --seed 42 --strength 0.3
"""

import argparse
import numpy as np
from bot.gym_env import make_env
from bot.actions import piece_to_agents, build_action_mask, NUM_AGENTS, ACTIONS_PER_AGENT
from bot.state import build_state, NUM_CHANNELS, BOARD_H, BOARD_W
from bot.reward import snap_pieces

CHANNEL_NAMES = []
_FEAT_NAMES = ["presence", "hp", "atk", "def", "can_act", "type0", "type1", "type2"]
for side in ["my"]:
    for layer in range(3):
        for feat in _FEAT_NAMES:
            CHANNEL_NAMES.append(f"{side}_{feat}_l{layer}")
for side in ["enemy"]:
    for layer in range(3):
        for feat in _FEAT_NAMES:
            CHANNEL_NAMES.append(f"{side}_{feat}_l{layer}")
CHANNEL_NAMES += ["terrain_town", "terrain_mtn"]
CHANNEL_NAMES += ["move_mask", "attack_mask"]
# total: 3*8+3*8+2+2 = 52


def get_tensor(env, perspective=None):
    perspective = perspective or env.current_player
    enemy = "PLAYER_B" if perspective == "PLAYER_A" else "PLAYER_A"
    return build_state(
        env.state_data["pieces"],
        env.state_data.get("towns", []),
        env.state_data.get("mountains", []),
        perspective, enemy,
    )


def print_tensor_at(state, xy, label="", channel_filter=None):
    x, y = xy
    print(f"  [{label}] pos=({x},{y})")
    for c in (channel_filter or range(NUM_CHANNELS)):
        val = state[c, y, x]
        if val != 0.0:
            print(f"    ch[{c:2d}] {CHANNEL_NAMES[c]:20s} = {val:.3f}")


def print_tensor_delta(before, after, xy, label=""):
    x, y = xy
    changed = False
    for c in range(NUM_CHANNELS):
        vb = before[c, y, x]
        va = after[c, y, x]
        if vb != va:
            if not changed:
                print(f"  [{label}] pos=({x},{y})")
                changed = True
            print(f"    ch[{c:2d}] {CHANNEL_NAMES[c]:20s}  {vb:.3f} \u2192 {va:.3f}")


def print_board(env):
    pieces = env.state_data["pieces"]
    towns = {(t["x"], t["y"]) for t in env.state_data.get("towns", [])}
    mountains = {(m["x"], m["y"]) for m in env.state_data.get("mountains", [])}
    grid = [[" .  " for _ in range(BOARD_W)] for _ in range(BOARD_H)]
    for y in range(BOARD_H):
        for x in range(BOARD_W):
            if (x, y) in towns and (x, y) in mountains:
                grid[y][x] = " TM "
            elif (x, y) in towns:
                grid[y][x] = " T  "
            elif (x, y) in mountains:
                grid[y][x] = " ^  "
    for p in pieces:
        x, y = p["pos"]["x"], p["pos"]["y"]
        pm = "A" if p["owner"] == "PLAYER_A" else "B"
        hp = int(p["hp"])
        grid[y][x] = f"{pm}{p['type'][0]}{hp:04d}"[-4:]
    print(f"\n{'=' * 120}")
    print(f"  Turn: {env.current_player}  Pieces: {len(pieces)}"
          f"  Over: {env.done}  Winner: {env.winner}")
    print(f"{'=' * 120}")
    print("    " + "".join(f"{i:4d}" for i in range(BOARD_W)))
    for y in range(BOARD_H):
        prefix = " " if y % 2 == 1 else ""
        print(f"{y:3d}{prefix}" + "".join(grid[y]))


def print_agent_map(env):
    agents = piece_to_agents(env.state_data["pieces"])
    print(f"\n--- Agent\u2192Piece ---")
    for i in range(NUM_AGENTS):
        p = agents[i]
        if p is not None:
            print(f"  [{i:2d}] {p['id']:20s}  hp={p['hp']:6.0f}"
                  f"  ({p['pos']['x']:2d},{p['pos']['y']:2d})"
                  f"  act={'N' if p.get('actionType') is None else 'Y'}"
                  f"  stun={p.get('mountStunTurns', 0)}")


def print_state_changes(prev_snap, curr_snap, acting):
    enemy = "PLAYER_B" if acting == "PLAYER_A" else "PLAYER_A"
    mc = {pid for pid, p in curr_snap.items() if p["owner"] == acting}
    ec = {pid for pid, p in curr_snap.items() if p["owner"] == enemy}
    mp = {pid for pid, p in prev_snap.items() if p["owner"] == acting}
    ep = {pid for pid, p in prev_snap.items() if p["owner"] == enemy}
    print(f"\n  --- Changes ({acting} acted) ---")
    for pid in ep - ec:
        print(f"  DESTROYED enemy {pid} ({prev_snap[pid]['type']})")
    for pid in mp - mc:
        print(f"  DESTROYED own {pid} ({prev_snap[pid]['type']})")
    for pid in ec:
        dh = prev_snap[pid]["hp"] - curr_snap[pid]["hp"]
        if dh > 0:
            print(f"  enemy {pid} dmg={dh:.0f} hp={prev_snap[pid]['hp']:.0f}\u2192{curr_snap[pid]['hp']:.0f}")
    for pid in mc:
        dh = prev_snap[pid]["hp"] - curr_snap[pid]["hp"]
        if dh > 0:
            print(f"  own {pid} dmg={dh:.0f} hp={prev_snap[pid]['hp']:.0f}\u2192{curr_snap[pid]['hp']:.0f}")
    pp = {pid: p["pos"] for pid, p in prev_snap.items()}
    cp = {pid: p["pos"] for pid, p in curr_snap.items()}
    for pid in mc & mp:
        if pp[pid] != cp[pid]:
            print(f"  own {pid} {pp[pid]} \u2192 {cp[pid]}")
    for pid in ec & ep:
        if pp[pid] != cp[pid]:
            print(f"  enemy {pid} {pp[pid]} \u2192 {cp[pid]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-id", help="connect to existing game by ID (HTTP mode only)")
    parser.add_argument("--local", action="store_true",
                        help="use local Python engine instead of backend HTTP")
    parser.add_argument("--seed", type=int, default=None,
                        help="fixed seed for deterministic board layout")
    parser.add_argument("--strength", type=float, default=0.0,
                        help="perturbation strength 0-1 (used with --seed)")
    args = parser.parse_args()

    perturb_seed = args.seed if args.seed is not None else 42
    perturb_strength = args.strength
    user_explicit_seed = args.seed is not None or args.strength != 0.0

    print("PocketWar Interactive Debug\n")
    env = make_env(http=not args.local)
    game_label = "local" if args.local else "HTTP"

    if args.game_id:
        if args.local:
            print("[error] --game-id not supported in local mode")
            return
        state, mask = env.load_game(args.game_id)
        print(f"[game] Loaded existing game: {args.game_id}")
    elif user_explicit_seed:
        state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
        label = "perturbed" if perturb_strength > 0 else "base"
        print(f"[game] ({game_label}) Created {label} game (seed={perturb_seed}, strength={perturb_strength:.2f}): {env.game_id}")
    else:
        found = env.find_active_game()
        if found:
            state, mask = found
            print(f"[game] ({game_label}) Auto-connected to frontend game: {env.game_id}")
        else:
            state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
            label = "perturbed" if perturb_strength > 0 else "base"
            print(f"[game] ({game_label}) Created {label} game (seed={perturb_seed}, strength={perturb_strength:.2f}): {env.game_id}")
    print(f"[game] Game ID: {env.game_id}")

    while True:
        print_board(env)
        print_agent_map(env)

        cur = get_tensor(env)
        print(f"\n  === State Tensor ({NUM_CHANNELS}x{BOARD_H}x{BOARD_W}) === ")
        for c in range(NUM_CHANNELS):
            nz = np.count_nonzero(cur[c])
            if nz > 0:
                vals = cur[c][cur[c] > 0]
                print(f"  ch[{c:2d}] {CHANNEL_NAMES[c]:20s}  nz={nz:4d}"
                      f"  [{vals.min():.3f}, {vals.max():.3f}] avg={vals.mean():.3f}")
            else:
                print(f"  ch[{c:2d}] {CHANNEL_NAMES[c]:20s}  empty")

        agents = piece_to_agents(env.state_data["pieces"])
        nz_positions = set()
        for p in env.state_data["pieces"]:
            xy = (p["pos"]["x"], p["pos"]["y"])
            if xy not in nz_positions:
                nz_positions.add(xy)
                print_tensor_at(cur, xy, label=p["id"])
        for m in env.state_data.get("mountains", []):
            xy = (m["x"], m["y"])
            if xy not in nz_positions:
                nz_positions.add(xy)
                print_tensor_at(cur, xy, label="mountain",
                                channel_filter=range(10, 12))

        print("\n--- Commands ---")
        print("  38 ints = action tensor (0=noop)")
        cmds = "R = reset   P <str> = set strength & reset"
        if not args.local:
            cmds += "   L <id> = load game   S = sync"
        cmds += "   Q = quit"
        print(f"  {cmds}")
        print(f"  [mode={game_label}  seed={perturb_seed}  strength={perturb_strength:.2f}]")
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line.upper() == "Q":
            break
        if line.upper() == "R":
            state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
            print(f"[game] Reset (seed={perturb_seed}, strength={perturb_strength:.2f}): {env.game_id}")
            continue
        if line.upper() == "RP":
            state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
            print(f"[game] Created perturbed game: {env.game_id}"
                  f"  seed={perturb_seed}  strength={perturb_strength:.2f}")
            continue
        if line.upper().startswith("P "):
            try:
                perturb_strength = max(0.0, min(1.0, float(line[2:].strip())))
            except ValueError:
                print("bad strength value")
                continue
            state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
            print(f"[game] Set strength={perturb_strength:.2f}, created perturbed game: {env.game_id}")
            continue
        if line.upper() == "S":
            if args.local:
                print("[info] refresh = re-read local state (always up to date)")
                state, mask = env.refresh()
            else:
                state, mask = env.refresh()
                print(f"[game] Synced to game {env.game_id} (turn: {env.current_player})")
            continue
        if line.upper().startswith("L "):
            if args.local:
                print("[error] --game-id / L command not supported in local mode")
                continue
            gid = line[2:].strip()
            state, mask = env.load_game(gid)
            print(f"[game] Loaded game: {gid}")
            continue

        try:
            parts = line.split()
            if len(parts) != NUM_AGENTS:
                print(f"need {NUM_AGENTS} ints, got {len(parts)}")
                continue
            actions = [int(x) for x in parts]
        except ValueError:
            print("bad input")
            continue
        for i in range(NUM_AGENTS):
            if actions[i] < 0 or actions[i] >= ACTIONS_PER_AGENT:
                actions[i] = 0

        acting = env.current_player
        prev_snap = snap_pieces(env.state_data["pieces"])
        pre = get_tensor(env)
        _, _, reward, done, info = env.step(actions)
        post = get_tensor(env)
        cur_snap = snap_pieces(env.state_data["pieces"])

        moved_positions = set()
        for pid, p in cur_snap.items():
            pp = prev_snap.get(pid)
            if pp and pp["pos"] != p["pos"]:
                moved_positions.add(pp["pos"])
                moved_positions.add(p["pos"])
        for pid, p in prev_snap.items():
            cp = cur_snap.get(pid)
            if cp and cp["pos"] != p["pos"]:
                moved_positions.add(p["pos"])
                moved_positions.add(cp["pos"])

        if moved_positions:
            print(f"\n  --- Tensor delta at moved positions ---")
            for xy in moved_positions:
                print_tensor_delta(pre, post, xy, label=str(xy))

        print_state_changes(prev_snap, cur_snap, acting)
        print(f"\n  >>> Reward = {reward:+.2f}    Next = {env.current_player}")
        if done:
            print_board(env)
            print("GAME OVER")
            try:
                cmd = input("R = restart, Q = quit > ").strip().upper()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if cmd == "R":
                state, mask = env.reset_perturbed(strength=perturb_strength, seed=perturb_seed)
                print(f"[game] Restarted (seed={perturb_seed}, strength={perturb_strength:.2f}): {env.game_id}")
            else:
                break


if __name__ == "__main__":
    main()
