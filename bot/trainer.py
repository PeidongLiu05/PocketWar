"""
PocketWar agent training entry point.

Modes:
  python -m bot.trainer                          Normal training (1000 episodes)
  python -m bot.trainer --episodes 5000           Custom episodes
  python -m bot.trainer --checkpoint warmup_actor.pth   Resume from checkpoint
  python -m bot.trainer --selfplay                Self-play training (warmup + selfplay)
  python -m bot.trainer --selfplay --checkpoint checkpoints/checkpoint_ep500.pth
  python -m bot.trainer --play                    Play mode: connect to frontend game
  python -m bot.trainer --play --game-id <ID>
"""

import argparse
import os
import signal
import sys
import numpy as np

# Import matplotlib before torch to avoid circular import in some conda envs
try:
    import matplotlib
    matplotlib.use('QtAgg')
    import matplotlib.pyplot
    del matplotlib
except Exception:
    pass

import torch
from tqdm import tqdm
from bot.gym_env import make_env
from bot.config import (
    STATE_SHAPE, NUM_AGENTS, ACTIONS_PER_AGENT, DEVICE,
    SAC_ACTOR_LR, SAC_CRITIC_LR, SAC_ALPHA_LR, SAC_TAU, SAC_GAMMA,
    WARMUP_EPISODES, SELFPLAY_EPISODES, BATCH_SIZE,
    UPDATES_PER_EPISODE, BUFFER_CAPACITY, MINIMAL_BUFFER_SIZE,
    OPPONENT_TAU, HARD_RESET_FREQ, CHECKPOINT_DIR, LOG_INTERVAL,
)

state_shape = STATE_SHAPE
num_agents = NUM_AGENTS
max_actions = ACTIONS_PER_AGENT
device = DEVICE

terminate_requested = False


def signal_handler(sig, frame):
    global terminate_requested
    terminate_requested = True


def handle_interrupt():
    global terminate_requested
    if not terminate_requested:
        return False
    terminate_requested = False
    while True:
        try:
            resp = input("\nTerminate training process (Y/N)? ").strip().upper()
        except (KeyboardInterrupt, EOFError):
            print()
            continue
        if resp == "Y":
            print("Training terminated by user.")
            sys.exit(0)
        elif resp == "N":
            print("Resuming...")
            return False


def load_checkpoint(path, agent):
    ckpt = torch.load(path, map_location=device, weights_only=True)
    agent.actor.load_state_dict(ckpt["actor"])
    agent.critic_1.load_state_dict(ckpt["critic_1"])
    agent.critic_2.load_state_dict(ckpt["critic_2"])
    if "opponent_actor" in ckpt and hasattr(agent, "opponent_actor"):
        agent.opponent_actor.load_state_dict(ckpt["opponent_actor"])
    opts = ckpt.get("optimizers", {})
    if "actor" in opts:
        agent.actor_optimizer.load_state_dict(opts["actor"])
    if "critic_1" in opts:
        agent.critic_1_optimizer.load_state_dict(opts["critic_1"])
    if "critic_2" in opts:
        agent.critic_2_optimizer.load_state_dict(opts["critic_2"])
    if "log_alpha" in opts:
        agent.log_alpha_optimizer.load_state_dict(opts["log_alpha"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-id", help="connect to existing game by ID")
    parser.add_argument("--play", action="store_true",
                        help="play mode: connect to frontend game and let agent act")
    parser.add_argument("--selfplay", action="store_true",
                        help="self-play training (warmup + selfplay phases)")
    parser.add_argument("--episodes", type=int, default=1000,
                        help="number of training episodes (normal mode)")
    parser.add_argument("--http", action="store_true",
                        help="use backend HTTP API instead of local engine")
    parser.add_argument("--warmup", type=int, default=WARMUP_EPISODES,
                        help="warmup episodes (selfplay mode)")
    parser.add_argument("--selfplay-episodes", type=int, default=SELFPLAY_EPISODES,
                        help="selfplay episodes (selfplay mode)")
    parser.add_argument("--tau", type=float, default=OPPONENT_TAU,
                        help="opponent soft-update tau")
    parser.add_argument("--hard-reset-freq", type=int, default=HARD_RESET_FREQ,
                        help="hard reset opponent frequency (episodes)")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--updates-per-ep", type=int, default=UPDATES_PER_EPISODE)
    parser.add_argument("--buffer-size", type=int, default=BUFFER_CAPACITY)
    parser.add_argument("--checkpoint",
                        help="resume from checkpoint file")
    parser.add_argument("--checkpoint-dir", default=CHECKPOINT_DIR)
    args = parser.parse_args()

    signal.signal(signal.SIGINT, signal_handler)

    env = make_env(http=args.http)

    if args.play:
        from bot.multi_head_sac import MultiHeadSAC, MultiHeadReplayBuffer

        agent = MultiHeadSAC(
            state_shape=state_shape,
            num_agents=num_agents,
            max_actions_per_agent=max_actions,
            actor_lr=SAC_ACTOR_LR, critic_lr=SAC_CRITIC_LR, alpha_lr=SAC_ALPHA_LR,
            target_entropy=-max_actions, tau=SAC_TAU, gamma=SAC_GAMMA,
            device=device,
        )

        if args.game_id:
            env.load_game(args.game_id)
        else:
            found = env.find_active_game()
            if not found:
                print("[error] No active game found. Start a game in the frontend first, "
                      "or use --game-id <uuid>")
                return

        from bot.test_interactive import print_board, print_tensor_at, get_tensor, CHANNEL_NAMES, NUM_CHANNELS
        from bot.actions import piece_to_agents, build_action_mask, decode_action

        print(f"[play] Connected to game: {env.game_id}")
        while True:
            state, mask = env.refresh()
            if env.done:
                print_board(env)
                print("GAME OVER")
                break

            print_board(env)
            cur = get_tensor(env)
            nz_positions = set()
            for p in env.state_data["pieces"]:
                xy = (p["pos"]["x"], p["pos"]["y"])
                if xy not in nz_positions:
                    nz_positions.add(xy)
                    print_tensor_at(cur, xy, label=p["id"])

            agents = piece_to_agents(env.state_data["pieces"])
            our_agents = [a for a in agents if a is not None and a["owner"] == env.current_player]
            if our_agents:
                print(f"\n[play] {env.current_player}'s turn — agent deciding...")
                actions = agent.take_action(state, mask)
                _, _, reward, done, info = env.step(actions)
                print(f"[play] Reward: {reward:+.2f}, Done: {done}")
                if done:
                    print_board(env)
                    print("GAME OVER")
                    break
                continue

            print("  S = sync   Q = quit")
            cmd = input("> ").strip().upper()
            if cmd == "Q":
                break

    elif args.selfplay:
        from bot.multi_head_sac_selfplay import SelfPlayMultiHeadSAC, train_selfplay
        from bot.multi_head_sac import MultiHeadReplayBuffer

        agent = SelfPlayMultiHeadSAC(
            state_shape=state_shape,
            num_agents=num_agents,
            max_actions_per_agent=max_actions,
            actor_lr=SAC_ACTOR_LR, critic_lr=SAC_CRITIC_LR, alpha_lr=SAC_ALPHA_LR,
            target_entropy=-max_actions, tau=SAC_TAU, gamma=SAC_GAMMA,
            device=device,
            opponent_tau=args.tau,
        )
        replay_buffer = MultiHeadReplayBuffer(capacity=args.buffer_size)

        start_ep = 0
        if args.checkpoint:
            load_checkpoint(args.checkpoint, agent)
            start_ep = int(os.path.splitext(os.path.basename(args.checkpoint))[0].split("_ep")[-1])
            tqdm.write(f"[resume] Loaded checkpoint {args.checkpoint}, resuming from episode {start_ep}")

        train_selfplay(
            env=env,
            agent=agent,
            replay_buffer=replay_buffer,
            warmup_episodes=args.warmup,
            selfplay_episodes=args.selfplay_episodes,
            tau=args.tau,
            hard_reset_freq=args.hard_reset_freq,
            updates_per_episode=args.updates_per_ep,
            batch_size=args.batch_size,
            checkpoint_dir=args.checkpoint_dir,
            start_episode=start_ep,
            interrupt_check=handle_interrupt,
        )

    else:
        from bot.multi_head_sac import MultiHeadSAC, MultiHeadReplayBuffer

        agent = MultiHeadSAC(
            state_shape=state_shape,
            num_agents=num_agents,
            max_actions_per_agent=max_actions,
            actor_lr=SAC_ACTOR_LR, critic_lr=SAC_CRITIC_LR, alpha_lr=SAC_ALPHA_LR,
            target_entropy=-max_actions, tau=SAC_TAU, gamma=SAC_GAMMA,
            device=device,
        )
        replay_buffer = MultiHeadReplayBuffer(capacity=args.buffer_size)

        start_ep = 0
        if args.checkpoint:
            load_checkpoint(args.checkpoint, agent)
            start_ep = int(os.path.splitext(os.path.basename(args.checkpoint))[0].split("_ep")[-1])
            tqdm.write(f"[resume] Loaded checkpoint {args.checkpoint}, resuming from episode {start_ep}")

        from bot.live_plot import LivePlot
        live_plot = LivePlot()

        pbar = tqdm(range(start_ep, start_ep + args.episodes), desc="Training")
        for episode in pbar:
            handle_interrupt()
            state, action_mask = env.reset()
            done = False
            episode_return = 0.0
            losses_acc = {"critic_1": [], "critic_2": [], "actor": [], "alpha": []}

            while not done:
                actions = agent.take_action(state, action_mask)
                next_state, next_mask, reward, done, info = env.step(actions)
                episode_return += reward
                replay_buffer.add(state, actions, reward, next_state, done)
                state, action_mask = next_state, next_mask

                if replay_buffer.size() > MINIMAL_BUFFER_SIZE:
                    for _ in range(args.updates_per_ep):
                        batch = replay_buffer.sample(args.batch_size)
                        transition_dict = {
                            "states": batch[0],
                            "actions": batch[1],
                            "rewards": batch[2],
                            "next_states": batch[3],
                            "dones": batch[4],
                        }
                        losses = agent.update(transition_dict)
                        for k in losses_acc:
                            losses_acc[k].append(losses[k])

            avg_losses = {k: float(np.mean(v)) if v else 0.0 for k, v in losses_acc.items()}
            pbar.set_postfix(reward=f"{episode_return:.2f}",
                             c1=f"{avg_losses['critic_1']:.3f}",
                             c2=f"{avg_losses['critic_2']:.3f}",
                             a=f"{avg_losses['actor']:.3f}",
                             al=f"{avg_losses['alpha']:.3f}")

            live_plot.add(episode + 1, {
                "reward": episode_return,
                "critic_1": avg_losses["critic_1"],
                "critic_2": avg_losses["critic_2"],
                "actor": avg_losses["actor"],
                "alpha": avg_losses["alpha"],
            })

            if (episode + 1) % 50 == 0:
                tqdm.write(
                    f"Episode {episode + 1} | Return: {episode_return:.2f} | "
                    f"C1: {avg_losses['critic_1']:.4f} C2: {avg_losses['critic_2']:.4f} | "
                    f"Actor: {avg_losses['actor']:.4f} Alpha: {avg_losses['alpha']:.4f}"
                )

            if (episode + 1) % 100 == 0:
                checkpoint = {
                    "actor": agent.actor.state_dict(),
                    "critic_1": agent.critic_1.state_dict(),
                    "critic_2": agent.critic_2.state_dict(),
                    "optimizers": {
                        "actor": agent.actor_optimizer.state_dict(),
                        "critic_1": agent.critic_1_optimizer.state_dict(),
                        "critic_2": agent.critic_2_optimizer.state_dict(),
                        "log_alpha": agent.log_alpha_optimizer.state_dict(),
                    },
                }
                ckpt_path = os.path.join(args.checkpoint_dir, f"checkpoint_ep{episode + 1}.pth")
                torch.save(checkpoint, ckpt_path)

        live_plot.close()


if __name__ == "__main__":
    main()
