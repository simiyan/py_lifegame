import random
from dataclasses import dataclass

from .residents import Life, next_state


Position = tuple[int, int]
NAMES = ("椿", "葵", "柊", "楓", "桜", "蓮", "菫", "萩")


PATTERN_LABELS = {
    "random": "ランダム",
    "blinker": "ブリンカー",
    "glider": "グライダー",
}
FIXED_PATTERNS = {
    "blinker": ((0, -1), (0, 0), (0, 1)),
    # This orientation travels down and right through births and deaths.
    "glider": ((-1, 0), (0, 1), (1, -1), (1, 0), (1, 1)),
}


def initial_positions(width: int, height: int, pattern="random", seed=None):
    """Return a centered preset or a random starting population.

    Args:
        width: Number of columns.
        height: Number of rows.
        pattern: A key in PATTERN_LABELS.
        seed: Optional random seed; ignored for deterministic presets.

    Raises:
        ValueError: If the pattern is unknown or does not fit.
    """
    if pattern == "random":
        rng = random.Random(seed)
        return {(r, c) for r in range(height) for c in range(width)
                if rng.randrange(2)}
    if pattern not in FIXED_PATTERNS:
        raise ValueError(f"不明な初期パターン: {pattern}")
    if width < 3 or height < 3:
        raise ValueError(f"{PATTERN_LABELS[pattern]}には3×3以上の盤面が必要です。")
    row, col = height // 2, width // 2
    return {(row + dr, col + dc) for dr, dc in FIXED_PATTERNS[pattern]}


@dataclass(frozen=True)
class Event:
    name: str
    action: str
    reason: str

    def message(self) -> str:
        detail = f"（{self.reason}）" if self.reason != self.action else ""
        return f"{self.name}: {self.action}{detail}"


class World:
    def __init__(self, width: int, height: int):
        if width < 1 or height < 1:
            raise ValueError("盤面の幅と高さは1以上にしてください。")
        self.width = width
        self.height = height
        self.generation = 0
        self.residents: dict[Position, Life] = {}
        self._serial = 0

    def _birth(self, generation: int) -> Life:
        self._serial += 1
        base = NAMES[(self._serial - 1) % len(NAMES)]
        return Life(f"{base}-{self._serial:04d}", generation)

    def seed(self, positions) -> None:
        if self.generation != 0 or self._serial:
            raise ValueError("初期配置は空の第0世代にだけ設定できます。")
        positions = sorted(set(positions))
        if any(not (0 <= r < self.height and 0 <= c < self.width)
               for r, c in positions):
            raise ValueError("初期配置に盤面外の座標が含まれています。")
        self.residents = {pos: self._birth(0) for pos in positions}

    def step(self) -> tuple[Event, ...]:
        # 現世代を読みながら別の盤面を作り、最後に一斉に入れ替える。
        # Read the old board and replace it only after all decisions are made.
        previous = self.residents
        generation = self.generation + 1
        following = {}
        events = []
        for r in range(self.height):
            for c in range(self.width):
                pos = (r, c)
                current = previous.get(pos)
                neighbors = sum(
                    (r + dr, c + dc) in previous
                    for dr in (-1, 0, 1)
                    for dc in (-1, 0, 1)
                    if dr or dc
                )
                alive, reason = next_state(current is not None, neighbors)
                if alive:
                    if current is not None:
                        following[pos] = current
                        events.append(Event(current.name, "生存", reason))
                    else:
                        resident = self._birth(generation)
                        following[pos] = resident
                        events.append(Event(resident.name, "誕生", reason))
                elif current is not None:
                    # 死亡記録には名前と理由だけ残し、座標も住人参照も残さない。
                    # Death events keep no coordinates or references to the resident.
                    events.append(Event(current.name, "死亡", reason))
        self.residents = following
        self.generation = generation
        return tuple(events)

    def render(self) -> str:
        return "\n".join(
            "".join("1" if (r, c) in self.residents else "0"
                    for c in range(self.width))
            for r in range(self.height)
        )
