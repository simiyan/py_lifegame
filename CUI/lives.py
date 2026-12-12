import random


# 次状態を計算する処理と、現在の状態に反映する処理を分ける。
# Compute the next state separately from applying it.
class life:
    manual_mode = "manual"
    auto_mode = "auto"

    def __init__(self, x, y, mode):
        # Coordinates are stored as (row, column).
        self.place = (x, y)

        # Manual initialization is not implemented.
        if self.manual_mode == mode:
            pass

        elif self.auto_mode == mode:
            self.current_status = random.randint(0, 1)

        self.next_status = 0

    def tell_status(self):
        return self.current_status

    def tell_place(self):
        return self.place

    # Store the next state and return it with its display reason.
    def change_status(self, around_sum):
        result = 0
        reason = ""
        if around_sum == 0 or around_sum == 1 or around_sum >= 4:
            result = 0
            reason = "過疎か過密"
        elif around_sum == 2:
            result = self.current_status
            reason = "生存"

        elif around_sum == 3:
            result = 1
            reason = "誕生"

        self.next_status = result
        return (result, reason)

    def my_life_tick(self):
        self.current_status = self.next_status
