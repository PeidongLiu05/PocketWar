import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import collections
import random
from bot.config import SAC_HIDDEN_DIM, SAC_INITIAL_ALPHA

# ------------------------- 经验回放缓冲区 -------------------------
class MultiHeadReplayBuffer:
    def __init__(self, capacity):
        self.buffer = collections.deque(maxlen=capacity)

    def add(self, state, actions, reward, next_state, done):
        # actions: list of int (每个棋子的动作索引)
        self.buffer.append((state, actions, reward, next_state, done))

    def sample(self, batch_size):
        transitions = random.sample(self.buffer, batch_size)
        state, actions, reward, next_state, done = zip(*transitions)
        # 将动作列表转换为 (batch, num_agents) 的张量
        actions = torch.tensor(np.array(actions), dtype=torch.long)
        return (np.array(state), actions, np.array(reward),
                np.array(next_state), np.array(done))

    def size(self):
        return len(self.buffer)


# ------------------------- 策略网络（多头输出） -------------------------
class MultiHeadPolicyNet(nn.Module):
    """
    输入：状态图像 (C, H, W)
    输出：每个棋子的动作概率分布 logits，shape = (batch, num_agents, max_actions_per_agent)
    """
    def __init__(self, state_shape, num_agents, max_actions_per_agent, hidden_dim=SAC_HIDDEN_DIM):
        super().__init__()
        self.num_agents = num_agents
        self.max_actions = max_actions_per_agent

        # CNN 特征提取器
        c, h, w = state_shape
        self.conv = nn.Sequential(
            nn.Conv2d(c, 32, kernel_size=3, stride=1, padding=1),
            nn.ReLU(),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Flatten()
        )
        # 计算CNN输出维度
        with torch.no_grad():
            sample = torch.zeros(1, c, h, w)
            feat_dim = self.conv(sample).shape[1]

        # 合并多头：一次 matmul 产生所有棋子的 logits
        self.fc_shared = nn.Linear(feat_dim, hidden_dim)
        self.head = nn.Linear(hidden_dim, num_agents * max_actions_per_agent)

    def forward(self, x):
        # x: (batch, C, H, W)
        x = self.conv(x)
        x = F.relu(self.fc_shared(x))            # (batch, hidden_dim)
        logits = self.head(x)                    # (batch, num_agents * max_actions)
        return logits.view(-1, self.num_agents, self.max_actions)


# ------------------------- 集中式Q网络 -------------------------
class CentralizedQNet(nn.Module):
    """
    输入：状态图像 + 所有棋子的动作（拼接）
    输出：标量 Q 值
    """
    def __init__(self, state_shape, num_agents, max_actions_per_agent, hidden_dim=SAC_HIDDEN_DIM):
        super().__init__()
        self.max_actions = max_actions_per_agent
        c, h, w = state_shape
        # CNN特征提取（同上）
        self.conv = nn.Sequential(
            nn.Conv2d(c, 32, kernel_size=3, stride=1, padding=1),
            nn.ReLU(),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Flatten()
        )
        with torch.no_grad():
            sample = torch.zeros(1, c, h, w)
            feat_dim = self.conv(sample).shape[1]

        # 动作输入维度：所有棋子的动作 one-hot 编码
        self.action_dim = num_agents * max_actions_per_agent

        self.fc = nn.Sequential(
            nn.Linear(feat_dim + self.action_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )

    def forward(self, state, actions):
        """
        state: (batch, C, H, W)
        actions: (batch, num_agents) 每个棋子的动作索引（整数）
        """
        batch_size = state.shape[0]
        # 提取图像特征
        state_feat = self.conv(state)                     # (batch, feat_dim)
        # 将动作转换为 one-hot 并展平
        actions_one_hot = F.one_hot(actions.long(), num_classes=self.max_actions).float()
        actions_flat = actions_one_hot.view(batch_size, -1)  # (batch, num_agents*max_actions)
        # 拼接特征和动作
        cat = torch.cat([state_feat, actions_flat], dim=1)   # (batch, feat_dim+action_dim)
        return self.fc(cat).squeeze(-1)                     # (batch,)


# ------------------------- 多头离散SAC算法 -------------------------
class MultiHeadSAC:
    def __init__(self, state_shape, num_agents, max_actions_per_agent,
                 actor_lr, critic_lr, alpha_lr, target_entropy, tau, gamma, device):
        self.num_agents = num_agents
        self.max_actions = max_actions_per_agent
        self.device = device

        # 策略网络
        self.actor = MultiHeadPolicyNet(state_shape, num_agents, max_actions_per_agent).to(device)
        # 两个Q网络（目标网络）
        self.critic_1 = CentralizedQNet(state_shape, num_agents, max_actions_per_agent).to(device)
        self.critic_2 = CentralizedQNet(state_shape, num_agents, max_actions_per_agent).to(device)
        self.target_critic_1 = CentralizedQNet(state_shape, num_agents, max_actions_per_agent).to(device)
        self.target_critic_2 = CentralizedQNet(state_shape, num_agents, max_actions_per_agent).to(device)

        self.target_critic_1.load_state_dict(self.critic_1.state_dict())
        self.target_critic_2.load_state_dict(self.critic_2.state_dict())

        self.actor_optimizer = torch.optim.Adam(self.actor.parameters(), lr=actor_lr)
        self.critic_1_optimizer = torch.optim.Adam(self.critic_1.parameters(), lr=critic_lr)
        self.critic_2_optimizer = torch.optim.Adam(self.critic_2.parameters(), lr=critic_lr)

        self.log_alpha = torch.tensor(np.log(SAC_INITIAL_ALPHA), dtype=torch.float, requires_grad=True, device=device)
        self.log_alpha_optimizer = torch.optim.Adam([self.log_alpha], lr=alpha_lr)
        self.target_entropy = target_entropy  # 通常为 -max_actions_per_agent
        self.gamma = gamma
        self.tau = tau

    def take_action(self, state, action_mask=None):
        """
        state: numpy array (C, H, W)
        action_mask: list of (num_agents, max_actions) 可选，1表示允许，0禁止
        返回: list of int (每个棋子的动作索引)
        """
        state = torch.tensor(np.array([state]), dtype=torch.float).to(self.device)
        logits = self.actor(state)                     # (1, num_agents, max_actions)
        probs = F.softmax(logits, dim=-1).squeeze(0)   # (num_agents, max_actions)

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

    def calc_target(self, rewards, next_states, dones):
        """
        计算 TD 目标
        rewards: (batch,)
        next_states: (batch, C, H, W)
        dones: (batch,)
        """
        with torch.no_grad():
            # 获取下一状态每个棋子的动作概率分布
            next_logits = self.actor(next_states)                # (batch, num_agents, max_actions)
            next_probs = F.softmax(next_logits, dim=-1)
            next_log_probs = F.log_softmax(next_logits, dim=-1)
            # 计算每个棋子的熵： - sum(p * log p) ，然后对所有棋子求和
            entropy_per_agent = -torch.sum(next_probs * next_log_probs, dim=-1)  # (batch, num_agents)
            total_entropy = entropy_per_agent.sum(dim=1, keepdim=True)           # (batch, 1)

            # 采样动作（用于Q网络，这里使用期望Q值）
            # 注意：集中式Q网络需要具体动作，我们不能用期望，必须采样或取期望的近似。
            # 传统离散SAC使用期望Q值，但我们的Q网络需要具体动作。简化方案：对每个棋子单独采样。
            # 此处为了稳定，对每个棋子采样一个动作，然后计算该动作下的Q值。
            sampled_actions = torch.multinomial(next_probs.view(-1, self.max_actions), 1).view(-1, self.num_agents)
            # 计算两个目标Q网络的最小值
            q1_next = self.target_critic_1(next_states, sampled_actions)   # (batch,)
            q2_next = self.target_critic_2(next_states, sampled_actions)
            min_q_next = torch.min(q1_next, q2_next).unsqueeze(1)           # (batch,1)
            next_value = min_q_next + self.log_alpha.exp() * total_entropy
            td_target = rewards.unsqueeze(1) + self.gamma * next_value * (1 - dones.unsqueeze(1))
        return td_target

    def update(self, transition_dict):
        """
        transition_dict 包含:
            'states': (batch, C, H, W)
            'actions': (batch, num_agents)
            'rewards': (batch,)
            'next_states': (batch, C, H, W)
            'dones': (batch,)
        """
        states = torch.tensor(transition_dict['states'], dtype=torch.float).to(self.device)
        actions = transition_dict['actions'].to(self.device)          # (batch, num_agents)
        rewards = torch.tensor(transition_dict['rewards'], dtype=torch.float).to(self.device)
        next_states = torch.tensor(transition_dict['next_states'], dtype=torch.float).to(self.device)
        dones = torch.tensor(transition_dict['dones'], dtype=torch.float).to(self.device)

        # 1. 更新Q网络
        td_target = self.calc_target(rewards, next_states, dones).detach()
        q1 = self.critic_1(states, actions).unsqueeze(1)
        q2 = self.critic_2(states, actions).unsqueeze(1)
        critic_1_loss = F.mse_loss(q1, td_target)
        critic_2_loss = F.mse_loss(q2, td_target)

        self.critic_1_optimizer.zero_grad()
        critic_1_loss.backward()
        self.critic_1_optimizer.step()

        self.critic_2_optimizer.zero_grad()
        critic_2_loss.backward()
        self.critic_2_optimizer.step()

        # 2. 更新策略网络（actor）
        logits = self.actor(states)                                    # (batch, num_agents, max_actions)
        probs = F.softmax(logits, dim=-1)
        log_probs = F.log_softmax(logits, dim=-1)
        # 每个棋子的熵
        entropy_per_agent = -torch.sum(probs * log_probs, dim=-1)      # (batch, num_agents)
        total_entropy = entropy_per_agent.sum(dim=1, keepdim=True)     # (batch, 1)

        # 对每个棋子采样动作（用于Q值计算）
        sampled_actions = torch.multinomial(probs.view(-1, self.max_actions), 1).view(-1, self.num_agents)
        q1_val = self.critic_1(states, sampled_actions)
        q2_val = self.critic_2(states, sampled_actions)
        min_q = torch.min(q1_val, q2_val).unsqueeze(1)                 # (batch, 1)

        actor_loss = torch.mean(-self.log_alpha.exp() * total_entropy - min_q)
        self.actor_optimizer.zero_grad()
        actor_loss.backward()
        self.actor_optimizer.step()

        # 3. 更新 alpha（温度系数）
        alpha_loss = torch.mean((total_entropy - self.target_entropy).detach() * self.log_alpha.exp())
        self.log_alpha_optimizer.zero_grad()
        alpha_loss.backward()
        self.log_alpha_optimizer.step()

        # 4. 软更新目标网络
        self.soft_update(self.critic_1, self.target_critic_1)
        self.soft_update(self.critic_2, self.target_critic_2)

        return {
            "critic_1": critic_1_loss.item(),
            "critic_2": critic_2_loss.item(),
            "actor": actor_loss.item(),
            "alpha": alpha_loss.item(),
        }

    def soft_update(self, net, target_net):
        for param_target, param in zip(target_net.parameters(), net.parameters()):
            param_target.data.copy_(param_target.data * (1.0 - self.tau) + param.data * self.tau)