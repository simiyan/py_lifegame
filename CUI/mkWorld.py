import time
from life_controller import controller

# 盤面を表示し、近傍を数えてから、準備済みの次状態を反映する。
# Each tick renders the board, counts neighbors, and applies pending states.
def life_game(x: int, y: int):
    lc = controller(x, y)
    lives = lc.summon_lives()
    int_generation = 0

    # Optional debug helper: inspect the board structure.
    # forSystemExplain(lives)

    while True:
        int_generation += 1
        lc.checkLivesStatus(lives, int_generation)
        lives = lc.tell_around_status(lives)
        lives = lc.go2next_generation(lives)

        time.sleep(0.1)


# Debug helper: print the board, row, and cell types.
def forSystemExplain(lives):
    print(type(lives))
    print(type(lives[0]))
    print(type(lives[0][0]))


if __name__ == '__main__':
    life_game(10, 10)
