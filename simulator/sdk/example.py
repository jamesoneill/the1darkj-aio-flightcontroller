"""Synthetic flow exercise. Read one virtual sample and flush one reply."""
import sys
def clip(x, limit):
    return max(-limit, min(limit, x))

for line in sys.stdin:
    time_ms, _, _, _, _, _, odom_x, odom_z, *_ = map(int, line.split())
    goal = 3000 if time_ms < 10_000 else 0
    print(clip(goal-odom_z, 400), clip(-odom_x, 200), 0, 95, flush=True)
