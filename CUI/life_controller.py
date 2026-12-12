import os
from lives import life
# 盤面は行のリスト。各行は列番号からセルを引く辞書。
# The board is a list of rows, each mapping column indices to cells.


class controller:
    world_x = 0
    world_y = 0

    def __init__(self, maxX, maxY):
        self.world_x = maxX
        self.world_y = maxY

        self.field_of_lives_row = []

    def summon_lives(self):
        for c in range(self.world_y):
            field_of_lives_column = {}
            for i in range(0, self.world_x, 1):
                # 手動配置は未実装。初期状態はランダム。
                # Manual placement is not implemented; start with random states.
                field_of_lives_column[i] = life(c, i, "auto")

            self.field_of_lives_row.append(field_of_lives_column)
        return self.field_of_lives_row

    # Count live neighbors for each cell.
    def tell_around_status(self, lives):
        for i in range(len(lives)):
            for livesID, objLives in lives[i].items():
                life_place = objLives.tell_place()

                around_places = self.calc_around_places(life_place)

                sum_status = self.hear_status(around_places, lives, life_place)

                # 次状態の計算は無効のまま。状態変化の理由表示は未実装。
                # Next-state calculation remains disabled. Reasons are not shown yet.
                # change_result = objLives.change_status(sum_status)

        return lives

    # Return the 3×3 neighborhood, including the center cell.
    def calc_around_places(self, myplace):
        minus_one = -1
        zero = 0
        plus_one = 1
        plus_two = 2

        result = []
        for i in range(minus_one, plus_two, plus_one):
            for j in range(minus_one, plus_two, plus_one):
                place = (myplace[zero] + i, myplace[plus_one] + j)
                result.append(place)
        return result

    # 自分自身は数えず、盤面の外は死セルとして扱う。
    # Skip the center cell and treat out-of-bounds cells as dead.
    def hear_status(self, places, lives, myplace):
        result = 0
        for place in places:
            targetx = place[1]
            targety = place[0]
            # Reject negative row indices to prevent Python's list wraparound.
            if targety < 0:
                result += 0
            elif myplace == place:
                pass
            else:
                try:
                    result += lives[targety][targetx].tell_status()
                except (KeyError, IndexError):
                    result += 0

        return result

    def go2next_generation(self, lives):
        for i in range(len(lives)):
            for livesID, objLives in lives[i].items():
                objLives.my_life_tick()

        return lives

    def checkLivesStatus(self, target, generation):
        OS_WIN = 'nt'
        OS_UNIX = 'posix'
        if os.name == OS_WIN:
            os.system('cls')
            
        elif os.name == OS_UNIX:
            os.system('clear')
            
        print(str(generation) + "世代")
        for i in range(len(target)):
            for livesID, objLives in target[i].items():
                print(objLives.tell_status(), end="")
            print()
