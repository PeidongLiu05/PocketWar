"""
Centralised configuration for PocketWar AI training.
All hyperparameters and shared infrastructure constants are defined here.
Override via CLI argument or environment variable at your own risk.
"""
import torch

# ── Board & Game Infrastructure ──────────────────────────────────────
BOARD_W = 26
BOARD_H = 16
MAX_STACK = 3

NUM_AGENTS = 38
ACTIONS_PER_AGENT = 57

PIECE_FEAT_DIM = 8
NUM_CHANNELS = 52
MAX_ATK = 800.0
MAX_DEF = 400.0

STATE_SHAPE = (NUM_CHANNELS, BOARD_H, BOARD_W)  # (52, 16, 26)

# ── Device ───────────────────────────────────────────────────────────
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ── SAC Algorithm ────────────────────────────────────────────────────
SAC_ACTOR_LR = 3e-4
SAC_CRITIC_LR = 3e-3
SAC_ALPHA_LR = 3e-4
SAC_TAU = 0.005
SAC_GAMMA = 0.99
SAC_INITIAL_ALPHA = 0.01
SAC_HIDDEN_DIM = 256

# ── Training Schedule ────────────────────────────────────────────────
WARMUP_EPISODES = 500
SELFPLAY_EPISODES = 5000
BATCH_SIZE = 256
UPDATES_PER_EPISODE = 3
BUFFER_CAPACITY = 100000
MINIMAL_BUFFER_SIZE = 1000

OPPONENT_TAU = 0.005
HARD_RESET_FREQ = 200

MAX_TURNS = 5000
PERTURB_SEED = 42

CHECKPOINT_DIR = "checkpoints"
LOG_INTERVAL = 100

# ── Benchmark ────────────────────────────────────────────────────────
BENCHMARK_STEPS = 500
BENCHMARK_N_UPDATES = 200
BENCHMARK_WARMUP = 20

# ── Reward Phase ─────────────────────────────────────────────────────
DEFAULT_PHASE = "warmup"
