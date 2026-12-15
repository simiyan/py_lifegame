from dataclasses import dataclass


@dataclass(frozen=True)
class Life:
    # 住人は生きている間だけ盤面に存在する。
    # A resident exists on the board only while alive.
    name: str
    born_at: int


def next_state(occupied: bool, neighbors: int) -> tuple[bool, str]:
    if neighbors == 3:
        return True, "維持" if occupied else "誕生"
    if occupied and neighbors == 2:
        return True, "維持"
    if occupied:
        return False, "過疎" if neighbors < 2 else "過密"
    return False, ""
