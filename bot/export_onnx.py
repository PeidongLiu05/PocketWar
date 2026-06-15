"""
Export trained MultiHeadPolicyNet actor from .pth checkpoint to ONNX.

Usage:
  python -m bot.export_onnx --checkpoint checkpoints/warmup_actor.pth --output model.onnx
  python -m bot.export_onnx --checkpoint checkpoints/checkpoint_ep500.pth --output model.onnx
"""

import argparse
import torch
import torch.onnx
from bot.multi_head_sac import MultiHeadPolicyNet
from bot.actions import NUM_AGENTS, ACTIONS_PER_AGENT

STATE_SHAPE = (52, 16, 26)


def export(checkpoint_path: str, output_path: str):
    model = MultiHeadPolicyNet(STATE_SHAPE, NUM_AGENTS, ACTIONS_PER_AGENT)
    model.eval()

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)

    if "actor" in checkpoint:
        model.load_state_dict(checkpoint["actor"])
        print(f"Loaded 'actor' from checkpoint: {checkpoint_path}")
    else:
        model.load_state_dict(checkpoint)
        print(f"Loaded model directly from: {checkpoint_path}")

    dummy_input = torch.randn(1, *STATE_SHAPE)

    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        input_names=["state"],
        output_names=["logits"],
        dynamic_axes={
            "state": {0: "batch"},
            "logits": {0: "batch"},
        },
        opset_version=17,
    )

    print(f"ONNX model exported to: {output_path}")
    print(f"  Input:  (batch, {', '.join(str(s) for s in STATE_SHAPE)})")
    print(f"  Output: (batch, {NUM_AGENTS}, {ACTIONS_PER_AGENT})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export trained actor to ONNX")
    parser.add_argument("--checkpoint", required=True, help="Path to .pth checkpoint")
    parser.add_argument("--output", default="model.onnx", help="Output ONNX file path")
    args = parser.parse_args()

    export(args.checkpoint, args.output)