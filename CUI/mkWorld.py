import argparse
import sys
import time
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lifegame.world import PATTERN_LABELS, World, initial_positions


def life_game(x: int, y: int, *, steps=None, interval=0.1,
              seed=None, pattern="random", show_survivors=False):
    world = World(x, y)
    world.seed(initial_positions(x, y, pattern, seed))

    def display():
        print(f"{world.generation}世代")
        print(world.render())

    display()
    while steps is None or world.generation < steps:
        if interval:
            time.sleep(interval)
        events = world.step()
        display()
        for event in events:
            if event.action == "生存" and not show_survivors:
                continue
            print(event.message())


def main():
    parser = argparse.ArgumentParser(description="住人の誕生と死を観察するライフゲーム")
    parser.add_argument("--width", type=int, default=10)
    parser.add_argument("--height", type=int, default=10)
    parser.add_argument("--steps", type=int)
    parser.add_argument("--interval", type=float, default=0.1)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--pattern", choices=PATTERN_LABELS, default="random")
    parser.add_argument("--show-survivors", action="store_true")
    args = parser.parse_args()
    if (args.steps is not None and args.steps < 0) or args.interval < 0:
        parser.error("stepsとintervalは0以上にしてください。")
    try:
        life_game(args.width, args.height, steps=args.steps,
                  interval=args.interval, seed=args.seed, pattern=args.pattern,
                  show_survivors=args.show_survivors)
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
