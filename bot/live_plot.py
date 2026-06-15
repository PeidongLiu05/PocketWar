import sys
import numpy as np

HAS_MPL = False
plt = None

try:
    import matplotlib
    # If trainer.py already imported pyplot, reuse it
    import matplotlib.pyplot as plt
    HAS_MPL = True
except Exception as e:
    print(f"[live_plot] matplotlib import failed: {e}", file=sys.stderr)
    HAS_MPL = False


class LivePlot:
    def __init__(self, max_points=500):
        self.max_points = max_points
        self.episodes = []
        self.data = {}
        self.fig = None
        self.axes = {}
        if not HAS_MPL:
            return
        plt.ion()
        self.fig, ((self.ax_reward, self.ax_actor), (self.ax_critic, self.ax_alpha)) = \
            plt.subplots(2, 2, figsize=(14, 8))
        self.fig.suptitle("Training Metrics", fontsize=14)
        self.axes["reward"] = self.ax_reward
        self.axes["actor_loss"] = self.ax_actor
        self.axes["critic_loss"] = self.ax_critic
        self.axes["alpha_loss"] = self.ax_alpha
        for ax, ylabel in [(self.ax_reward, "Reward"), (self.ax_actor, "Actor Loss"),
                           (self.ax_critic, "Critic Loss"), (self.ax_alpha, "Alpha Loss")]:
            ax.set_ylabel(ylabel)
            ax.set_xlabel("Episode")
        self.fig.tight_layout()
        plt.show(block=False)

    def add(self, episode, values):
        self.episodes.append(episode)
        for k, v in values.items():
            if k not in self.data:
                self.data[k] = []
            self.data[k].append(v)
            if len(self.data[k]) > self.max_points:
                self.data[k] = self.data[k][-self.max_points:]
        if len(self.episodes) > self.max_points:
            self.episodes = self.episodes[-self.max_points:]

        if not HAS_MPL:
            return

        for label, ax_key in [("reward", "reward"), ("actor", "actor_loss"),
                              ("critic_1", "critic_loss"), ("critic_2", "critic_loss"),
                              ("alpha", "alpha_loss")]:
            if label not in self.data:
                continue
            ax = self.axes[ax_key]
            ax.clear()
            x = self.episodes[-len(self.data[label]):]
            ax.plot(x, self.data[label], linewidth=0.8)
            ax.grid(True, alpha=0.3)

        self.fig.tight_layout()
        plt.pause(0.01)

    def close(self):
        if HAS_MPL and self.fig:
            plt.ioff()
            plt.close(self.fig)
