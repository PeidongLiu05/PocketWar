"""
Self-play training for PocketWar using MultiHeadSAC.

Two phases:
  1. Warmup: Red agent vs static opponent (opponent does nothing),
     with server-side progressive perturbation (seed=42 base layout).
  2. Self-play: Red agent vs soft-updated opponent network.

Environment: PocketWarEnv (wraps Java REST API).
The env.step() processes one player's full turn then sends END_TURN.
"""

import os
import numpy as np
import torch
import torch.nn.functional as F
from tqdm import tqdm
from bot.multi_head_sac import MultiHeadSAC, MultiHeadReplayBuffer, MultiHeadPolicyNet
from bot.reward import snap_pieces, build_terrain_lookup, calculate_warmup_reward
from bot.live_plot import LivePlot
from bot.config import (
    PERTURB_SEED, MAX_TURNS, MINIMAL_BUFFER_SIZE, CHECKPOINT_DIR,
    LOG_INTERVAL, WARMUP_EPISODES, SELFPLAY_EPISODES,
    OPPONENT_TAU, HARD_RESET_FREQ, BATCH_SIZE, UPDATES_PER_EPISODE,
)


class SelfPlayMultiHeadSAC(MultiHeadSAC):
    def __init__(self, state_shape, num_agents, max_actions_per_agent,
                 actor_lr, critic_lr, alpha_lr, target_entropy, tau, gamma, device,
                 opponent_tau=0.005):
        super().__init__(state_shape, num_agents, max_actions_per_agent,
                         actor_lr, critic_lr, alpha_lr, target_entropy, tau, gamma, device)
        self.opponent_actor = MultiHeadPolicyNet(state_shape, num_agents, max_actions_per_agent).to(device)
        self.opponent_actor.load_state_dict(self.actor.state_dict())
        self.opponent_tau = opponent_tau
        self.opponent_update_counter = 0

    def soft_update_opponent(self):
        for target_param, param in zip(self.opponent_actor.parameters(), self.actor.parameters()):
            target_param.data.copy_(
                target_param.data * (1.0 - self.opponent_tau) + param.data * self.opponent_tau
            )
        self.opponent_update_counter += 1

    def hard_update_opponent(self):
        self.opponent_actor.load_state_dict(self.actor.state_dict())

    def get_opponent_action(self, state, action_mask=None):
        state = torch.tensor(np.array([state]), dtype=torch.float).to(self.device)
        logits = self.opponent_actor(state)
        probs = F.softmax(logits, dim=-1).squeeze(0)

        if action_mask is not None:
            mask = torch.tensor(np.array(action_mask), dtype=torch.float).to(self.device)
            masked_probs = probs * mask
            mask_sum = masked_probs.sum(dim=-1, keepdim=True)
            uniform = torch.ones_like(masked_probs) / masked_probs.size(-1)
            masked_probs = torch.where(mask_sum > 0, masked_probs / mask_sum, uniform)
            dist = torch.distributions.Categorical(masked_probs)
        else:
            dist = torch.distributions.Categorical(probs)

        return dist.sample().tolist()


def static_action(num_agents):
    return [0] * num_agents


# ------------------------------------------------------------
# 渐进式随机扰动 (后端实现)
# ------------------------------------------------------------

def strength_schedule(ep, warmup_episodes):
    """
    分段线性强度调度:
      ep < 200:          strength = 0.0 (完全固定)
      200 <= ep < 400:   strength = (ep-200)/200 * 0.5
      ep >= 400:         strength = 0.5 + (ep-400)/100 * 0.5
    """
    if ep < warmup_episodes * 0.4:
        return 0.0
    elif ep < warmup_episodes * 0.8:
        t = (ep - warmup_episodes * 0.4) / (warmup_episodes * 0.4)
        return t * 0.5
    else:
        t = (ep - warmup_episodes * 0.8) / (warmup_episodes * 0.2)
        return 0.5 + min(t, 1.0) * 0.5


def setup_perturbed_game(env, strength):
    """
    通过后端 API 创建带扰动的对局。
    每次使用固定 seed=42 生成基准布局，后端再按 strength 扰动。
    """
    return env.reset_perturbed(strength=strength, seed=PERTURB_SEED)


def turn_reward_from_perspective(env, prev_snap, perspective):
    curr_snap = snap_pieces(env.state_data["pieces"])
    terrain_lookup = build_terrain_lookup(
        env.state_data.get("towns", []),
        env.state_data.get("mountains", []),
    )
    reward = calculate_warmup_reward(
        prev_snap, curr_snap, terrain_lookup,
        perspective, False, None,
        [], set(), False, env=None,
    )
    return reward, curr_snap


def step_turn(env, actions, perspective):
    prev_snap = snap_pieces(env.state_data["pieces"])
    next_state, next_mask, _, done, info = env.step(actions)
    turn_reward, _ = turn_reward_from_perspective(env, prev_snap, perspective)
    return next_state, next_mask, turn_reward, done, info


def self_play_game(env, agent, num_agents, max_turns=MAX_TURNS):
    """
    Play one full self-play game.
    Returns (trajectories, winner).
    Each trajectory element: (state, actions, reward_from_red, next_state, done)
    """
    state, mask = env.reset()
    done = False
    turn = 0
    trajectories = []
    winner = None

    while not done and turn < max_turns:
        state_before = state.copy()
        mask_before = mask.copy() if mask is not None else None
        prev_snap_red = snap_pieces(env.state_data["pieces"])

        red_actions = agent.take_action(state_before, mask_before)
        next_state, next_mask, _, done, info = env.step(red_actions)
        red_reward, _ = turn_reward_from_perspective(env, prev_snap_red, "PLAYER_A")
        trajectories.append((state_before, red_actions, red_reward, next_state, done))
        state, mask = next_state, next_mask
        turn += 1
        if done:
            winner = info.get("winner")
            break

        state_before = state.copy()
        mask_before = mask.copy() if mask is not None else None
        prev_snap_blue = snap_pieces(env.state_data["pieces"])

        blue_actions = agent.get_opponent_action(state_before, mask_before)
        next_state, next_mask, _, done, info = env.step(blue_actions)
        blue_reward, _ = turn_reward_from_perspective(env, prev_snap_blue, "PLAYER_B")
        trajectories.append((state_before, blue_actions, -blue_reward, next_state, done))
        state, mask = next_state, next_mask
        turn += 1
        if done:
            winner = info.get("winner")

    return trajectories, winner


def train_selfplay(env, agent, replay_buffer,
                   warmup_episodes=WARMUP_EPISODES,
                   selfplay_episodes=SELFPLAY_EPISODES,
                   tau=OPPONENT_TAU,
                   hard_reset_freq=HARD_RESET_FREQ,
                   updates_per_episode=UPDATES_PER_EPISODE,
                   batch_size=BATCH_SIZE,
                   minimal_buffer_size=MINIMAL_BUFFER_SIZE,
                   checkpoint_dir=CHECKPOINT_DIR,
                   start_episode=0,
                   interrupt_check=None):
    os.makedirs(checkpoint_dir, exist_ok=True)
    log_interval = LOG_INTERVAL

    # Phase 1: Warmup with static opponent
    print("Phase 1: Warmup with static opponent")
    warmup_plot = LivePlot()
    if start_episode >= warmup_episodes:
        tqdm.write(f"[resume] Skipping warmup phase (start_episode={start_episode} >= warmup_episodes={warmup_episodes})")
    else:
        pbar = tqdm(range(start_episode, warmup_episodes), desc="Warmup")
        for ep in pbar:
            if interrupt_check:
                interrupt_check()
            strength = strength_schedule(ep, warmup_episodes)
            state, mask = setup_perturbed_game(env, strength)
            done = False
            episode_return = 0.0
            midline_set = set()
            losses_acc = {"critic_1": [], "critic_2": [], "actor": [], "alpha": []}

            while not done:
                state_before = state.copy()
                mask_before = mask.copy() if mask is not None else None
                prev_snap = snap_pieces(env.state_data["pieces"])

                red_actions = agent.take_action(state_before, mask_before)
                next_state, next_mask, _, done, info = env.step(red_actions)
                curr_snap = snap_pieces(env.state_data["pieces"])
                terrain_lookup = build_terrain_lookup(
                    env.state_data.get("towns", []),
                    env.state_data.get("mountains", []),
                )
                remaining = [s for s in env.legal_action_strs
                             if s != "END_TURN:" and not s.startswith("END_TURN")]
                red_reward = calculate_warmup_reward(
                    prev_snap, curr_snap, terrain_lookup,
                    "PLAYER_A", env.done, env.winner,
                    env.turn_actions, midline_set,
                    len(remaining) > 0, env=env,
                )
                replay_buffer.add(state_before, red_actions, red_reward, next_state, done)
                state, mask = next_state, next_mask
                episode_return += red_reward
                if done:
                    break

                state_before = state.copy()
                mask_before = mask.copy() if mask is not None else None

                blue_actions = static_action(agent.num_agents)
                next_state, next_mask, _, done, info = env.step(blue_actions)
                state, mask = next_state, next_mask
                if done:
                    break

                if replay_buffer.size() >= minimal_buffer_size:
                    for _ in range(updates_per_episode):
                        batch = replay_buffer.sample(batch_size)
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
            pbar.set_postfix(reward=f"{episode_return:.2f}", strength=f"{strength:.2f}",
                             c1=f"{avg_losses['critic_1']:.3f}",
                             a=f"{avg_losses['actor']:.3f}")

            warmup_plot.add(ep + 1, {
                "reward": episode_return,
                "critic_1": avg_losses["critic_1"],
                "critic_2": avg_losses["critic_2"],
                "actor": avg_losses["actor"],
                "alpha": avg_losses["alpha"],
            })

            if (ep + 1) % 50 == 0:
                tqdm.write(
                    f"Warmup Episode {ep + 1} | Return: {episode_return:.2f} | "
                    f"C1: {avg_losses['critic_1']:.4f} C2: {avg_losses['critic_2']:.4f} | "
                    f"Actor: {avg_losses['actor']:.4f} Alpha: {avg_losses['alpha']:.4f}"
                )

            if (ep + 1) % 100 == 0:
                ckpt_path = os.path.join(checkpoint_dir, f"warmup_checkpoint_ep{ep + 1}.pth")
                torch.save({"actor": agent.actor.state_dict()}, ckpt_path)

        torch.save(agent.actor.state_dict(), os.path.join(checkpoint_dir, "warmup_actor.pth"))

    # Phase 2: Self-play with soft-update opponent
    print("Phase 2: Self-play with soft-update opponent")
    agent.hard_update_opponent()
    selfplay_plot = LivePlot()

    sp_start = max(0, start_episode - warmup_episodes)
    pbar = tqdm(range(sp_start, selfplay_episodes), desc="Self-play")
    for ep in pbar:
        if interrupt_check:
            interrupt_check()
        trajectories, winner = self_play_game(env, agent, agent.num_agents)

        for traj in trajectories:
            replay_buffer.add(traj[0], traj[1], traj[2], traj[3], traj[4])

        losses_acc = {"critic_1": [], "critic_2": [], "actor": [], "alpha": []}
        if replay_buffer.size() >= minimal_buffer_size:
            for _ in range(updates_per_episode):
                batch = replay_buffer.sample(batch_size)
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

        agent.soft_update_opponent()

        avg_losses = {k: float(np.mean(v)) if v else 0.0 for k, v in losses_acc.items()}
        red_return = sum(t[2] for t in trajectories if t[2] > 0)
        win = 1 if winner == "PLAYER_A" else 0
        pbar.set_postfix(reward=f"{red_return:.2f}", win=f"{win}",
                         c1=f"{avg_losses['critic_1']:.3f}",
                         a=f"{avg_losses['actor']:.3f}")

        selfplay_plot.add(ep + 1 + warmup_episodes, {
            "reward": red_return,
            "critic_1": avg_losses["critic_1"],
            "critic_2": avg_losses["critic_2"],
            "actor": avg_losses["actor"],
            "alpha": avg_losses["alpha"],
        })

        if (ep + 1) % 50 == 0:
            tqdm.write(
                f"Self-play Episode {ep + 1 + warmup_episodes} | "
                f"Red Return: {red_return:.2f} Win: {win} | "
                f"C1: {avg_losses['critic_1']:.4f} C2: {avg_losses['critic_2']:.4f} | "
                f"Actor: {avg_losses['actor']:.4f} Alpha: {avg_losses['alpha']:.4f}"
            )

        if (ep + 1) % hard_reset_freq == 0:
            agent.hard_update_opponent()
            tqdm.write(f"Hard reset opponent at episode {ep + 1 + warmup_episodes}")

        if (ep + 1) % 100 == 0:
            checkpoint = {
                "actor": agent.actor.state_dict(),
                "critic_1": agent.critic_1.state_dict(),
                "critic_2": agent.critic_2.state_dict(),
                "opponent_actor": agent.opponent_actor.state_dict(),
                "optimizers": {
                    "actor": agent.actor_optimizer.state_dict(),
                    "critic_1": agent.critic_1_optimizer.state_dict(),
                    "critic_2": agent.critic_2_optimizer.state_dict(),
                    "log_alpha": agent.log_alpha_optimizer.state_dict(),
                },
            }
            total_ep = ep + 1 + warmup_episodes
            torch.save(checkpoint, os.path.join(checkpoint_dir, f"checkpoint_ep{total_ep}.pth"))

    selfplay_plot.close()
    warmup_plot.close()
    print("Training finished.")
