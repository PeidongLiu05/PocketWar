"""
Hyperparameter benchmark for PocketWar RL training.

Measures two separate phases per config:
  1. Game stepping throughput (env.step, no training)
  2. Training update throughput (agent.update in isolation)

Then estimates combined speed for real training scenarios.

Usage:
  python -m bot.benchmark_hparams --sweep
  python -m bot.benchmark_hparams --batch-size 256 --updates 3 --episodes 5
"""

import argparse
import os
import sys
import time
import json
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.gym_env import make_env
from bot.multi_head_sac import MultiHeadSAC, MultiHeadReplayBuffer
from bot.config import (
    STATE_SHAPE, NUM_AGENTS, ACTIONS_PER_AGENT, DEVICE,
    SAC_ACTOR_LR, SAC_CRITIC_LR, SAC_ALPHA_LR, SAC_TAU, SAC_GAMMA,
    BATCH_SIZE, UPDATES_PER_EPISODE, BUFFER_CAPACITY, MINIMAL_BUFFER_SIZE,
    WARMUP_EPISODES, SELFPLAY_EPISODES,
    BENCHMARK_STEPS, BENCHMARK_N_UPDATES, BENCHMARK_WARMUP,
)

state_shape = STATE_SHAPE
num_agents = NUM_AGENTS
max_actions = ACTIONS_PER_AGENT
device = DEVICE

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


class Timer:
    def __init__(self):
        self.t0 = None
    def start(self):
        torch.cuda.synchronize() if torch.cuda.is_available() else None
        self.t0 = time.time()
    def stop(self, label=""):
        torch.cuda.synchronize() if torch.cuda.is_available() else None
        elapsed = time.time() - self.t0
        return elapsed


def measure_fps(agent, env, buffer, steps=500):
    """Measure game stepping FPS (inference + env, no training)."""
    state, mask = env.reset()
    timer = Timer()
    timer.start()
    step_count = 0
    for _ in range(steps):
        actions = agent.take_action(state, mask)
        ns, nm, r, d, info = env.step(actions)
        buffer.add(state, actions, r, ns, d)
        state, mask = ns, nm
        step_count += 1
        if d:
            state, mask = env.reset()
    elapsed = timer.stop()
    return step_count / elapsed, elapsed


def measure_ups(agent, buffer, batch_size, n_updates=200, warmup=20):
    """Measure training update throughput (updates/s)."""
    if buffer.size() < batch_size:
        return 0, 0
    for _ in range(warmup):
        batch = buffer.sample(batch_size)
        td = {"states": batch[0], "actions": batch[1], "rewards": batch[2],
              "next_states": batch[3], "dones": batch[4]}
        agent.update(td)
    timer = Timer()
    timer.start()
    for _ in range(n_updates):
        batch = buffer.sample(batch_size)
        td = {"states": batch[0], "actions": batch[1], "rewards": batch[2],
              "next_states": batch[3], "dones": batch[4]}
        agent.update(td)
    elapsed = timer.stop()
    return n_updates / elapsed, elapsed


def run_episode(env, agent, buffer, batch_size, updates_per_ep, minimal_buffer_size=1000):
    """Run one full episode (train loop)."""
    state, mask = env.reset()
    done = False
    ep_ret = 0.0
    steps = 0
    while not done:
        actions = agent.take_action(state, mask)
        ns, nm, r, d, info = env.step(actions)
        ep_ret += r
        buffer.add(state, actions, r, ns, d)
        state, mask = ns, nm
        steps += 1
        if buffer.size() >= minimal_buffer_size:
            for _ in range(updates_per_ep):
                batch = buffer.sample(batch_size)
                td = {"states": batch[0], "actions": batch[1], "rewards": batch[2],
                      "next_states": batch[3], "dones": batch[4]}
                agent.update(td)
    return ep_ret, steps


def bench_one_config(batch_size, updates_per_episode, train_episodes=3, skip_train=False):
    print(f"\n{'='*60}")
    print(f"  batch_size={batch_size}, updates_per_episode={updates_per_episode}")
    print(f"{'='*60}")

    env = make_env(http=False)
    agent = MultiHeadSAC(
        state_shape, num_agents, max_actions,
        actor_lr=SAC_ACTOR_LR, critic_lr=SAC_CRITIC_LR, alpha_lr=SAC_ALPHA_LR,
        target_entropy=-max_actions, tau=SAC_TAU, gamma=SAC_GAMMA, device=device,
    )
    buffer = MultiHeadReplayBuffer(capacity=BUFFER_CAPACITY)

    # Phase 1: measure game FPS (fill buffer simultaneously)
    print("  [phase 1] Measuring game step throughput...")
    fps, fps_time = measure_fps(agent, env, buffer, steps=BENCHMARK_STEPS)
    print(f"    Game: {fps:.1f} steps/s ({fps_time:.1f}s for 500 steps)")

    # Phase 2: measure training throughput
    print("  [phase 2] Measuring training update throughput...")
    ups, ups_time = measure_ups(agent, buffer, batch_size, n_updates=BENCHMARK_N_UPDATES)
    print(f"    Train: {ups:.1f} updates/s ({ups_time:.1f}s for 200 updates, bs={batch_size})")

    # Phase 3: full training loop
    if skip_train:
        print("  [phase 3] Skipped (--skip-train)")
        rewards = [0]
        times = [0]
        tot_steps = 500
    else:
        print(f"  [phase 3] Training for {train_episodes} episodes...")
    hw_stats = {"gpu_mem_mb": 0, "cpu_percent": 0, "ram_used_gb": 0}
    rewards = []
    times = []
    tot_steps = 0
    for ep in range(train_episodes):
        t0 = time.time()
        ret, steps = run_episode(env, agent, buffer, batch_size, updates_per_episode)
        elapsed = time.time() - t0
        rewards.append(ret)
        times.append(elapsed)
        tot_steps += steps
        if torch.cuda.is_available():
            hw_stats["gpu_mem_mb"] = torch.cuda.memory_allocated() / 1024 / 1024
        if HAS_PSUTIL:
            hw_stats["cpu_percent"] = psutil.cpu_percent(interval=0)
            hw_stats["ram_used_gb"] = psutil.virtual_memory().used / 1e9
            print(f"    ep {ep+1:2d}: R={ret:+.0f} {elapsed:.1f}s ({steps} steps) "
                  f"GPU={hw_stats['gpu_mem_mb']:.0f}MB CPU={hw_stats['cpu_percent']}% "
                  f"RAM={hw_stats['ram_used_gb']:.1f}G")

    if skip_train:
        tot_steps = max(tot_steps, 500)
        rewards = [0]

    # Estimate for a full selfplay training run
    total_episodes = WARMUP_EPISODES + SELFPLAY_EPISODES  # e.g. 5500
    avg_steps_per_ep = tot_steps / train_episodes
    est_game_time = (avg_steps_per_ep * total_episodes) / fps
    est_train_updates = avg_steps_per_ep * total_episodes * updates_per_episode
    est_train_time = est_train_updates / ups if ups > 0 else 0
    est_total_time = est_game_time + est_train_time

    return {
        "batch_size": batch_size,
        "updates_per_episode": updates_per_episode,
        "game_fps": round(fps, 1),
        "train_ups": round(ups, 1),
        "avg_reward": round(np.mean(rewards), 0),
        "avg_time_per_ep": round(np.mean(times), 1),
        "avg_steps_per_ep": round(avg_steps_per_ep, 0),
        "peak_gpu_mem_mb": round(hw_stats["gpu_mem_mb"], 0),
        "est_total_hours": round(est_total_time / 3600, 2),
        "est_training_hours": round(est_train_time / 3600, 2),
        "est_game_hours": round(est_game_time / 3600, 2),
    }


def print_sweep(results, title):
    print(f"\n{'='*100}")
    print(f"  {title}")
    print(f"{'='*100}")
    print(f"{'Config':>22} | {'Env':>8} {'Train':>8} | {'Reward':>8} {'s/ep':>8} | "
          f"{'GPU Mem':>8} | {'Est. Total':>12}")
    print(f"{'-'*100}")
    for r in results:
        label = f"bs={r['batch_size']} up={r['updates_per_episode']}"
        print(f"{label:>22} | "
              f"{r['game_fps']:>6.0f}s/s {r['train_ups']:>6.0f}u/s | "
              f"{r['avg_reward']:>+8.0f} {r['avg_time_per_ep']:>7.1f} | "
              f"{r['peak_gpu_mem_mb']:>7.0f}MB | "
              f"{r['est_total_hours']:>7.2f}h")

    best = min(results, key=lambda r: r['est_total_hours'])
    print(f"\n  >> Fastest: bs={best['batch_size']}, up={best['updates_per_episode']} "
          f"({best['est_total_hours']:.2f}h est.)")
    best_q = max(results, key=lambda r: abs(r['avg_reward']) if abs(r['avg_reward']) > 0 else -1)
    print(f"  >> Best quality: bs={best_q['batch_size']}, up={best_q['updates_per_episode']} "
          f"(reward={best_q['avg_reward']:.0f})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--updates", type=int, default=UPDATES_PER_EPISODE)
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--sweep", action="store_true", help="run batch_size & updates sweep")
    parser.add_argument("--sweep-batch", action="store_true", help="sweep batch_size")
    parser.add_argument("--sweep-updates", action="store_true", help="sweep updates_per_episode")
    parser.add_argument("--skip-train", action="store_true", help="skip training phase (only measure FPS/UPS)")
    args = parser.parse_args()

    print(f"Device: {device}")
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        total_mem = getattr(props, 'total_memory', getattr(props, 'total_mem', 12288)) / 1e9
        print(f"GPU: {torch.cuda.get_device_name(0)}, Mem: {total_mem:.1f}GB")
    if HAS_PSUTIL:
        print(f"CPU: {psutil.cpu_count(logical=True)} cores, RAM: {psutil.virtual_memory().total/1e9:.1f}GB")

    # Quick hardware baseline: monitor idle and peak
    if torch.cuda.is_available():
        print(f"GPU idle mem: {torch.cuda.memory_allocated()/1024/1024:.0f}MB")
    if HAS_PSUTIL:
        print(f"CPU idle: {psutil.cpu_percent(interval=0.3):.0f}%, "
              f"RAM: {psutil.virtual_memory().used/1e9:.1f}/{psutil.virtual_memory().total/1e9:.1f}GB")

    if args.sweep:
        results = []
        for bs in [64, 128, 256, 512]:
            for upe in [1, 3, 5]:
                torch.cuda.empty_cache() if torch.cuda.is_available() else None
                r = bench_one_config(bs, upe, args.episodes, args.skip_train)
                results.append(r)
                with open("benchmark_results.json", "w") as f:
                    json.dump(results, f, indent=2)
        print_sweep(results, "Full sweep")
    elif args.sweep_batch:
        results = []
        for bs in [64, 128, 256, 512]:
            torch.cuda.empty_cache() if torch.cuda.is_available() else None
            r = bench_one_config(bs, args.updates, args.episodes, args.skip_train)
            results.append(r)
            with open("benchmark_results.json", "w") as f:
                json.dump(results, f, indent=2)
        print_sweep(results, f"batch_size sweep (updates={args.updates})")
    elif args.sweep_updates:
        results = []
        for upe in [1, 3, 5, 10]:
            torch.cuda.empty_cache() if torch.cuda.is_available() else None
            r = bench_one_config(args.batch_size, upe, args.episodes, args.skip_train)
            results.append(r)
            with open("benchmark_results.json", "w") as f:
                json.dump(results, f, indent=2)
        print_sweep(results, f"updates_per_ep sweep (batch_size={args.batch_size})")
    else:
        r = bench_one_config(args.batch_size, args.updates, args.episodes, args.skip_train)
        print(f"\nResult: {json.dumps(r, indent=2)}")


if __name__ == "__main__":
    main()
