"""Цахилгаан шатны төгсгөлөг автомат: 12 давхар, 4 лифт.

Ажиллуулах:
    python elevator.py          гараар удирдах
    python elevator.py demo     бэлэн жишээ
    python elevator.py test     автоматыг бүрэн шалгах
"""
import sys
from collections import deque
from typing import NamedTuple

FLOORS = 12
LIFTS = 4

# Горим: зогсоо, дээш, доош, хаалга нээлттэй (дээш чиглэлтэй / доош чиглэлтэй)
IDLE, UP, DOWN, OPEN_UP, OPEN_DOWN = "I", "U", "D", "OU", "OD"
TICK = "t"  # цагийн нэг алхам; бусад оролт нь 1..12 давхрын дуудлага


class State(NamedTuple):
    floor: int     # 1..12
    mode: str      # I, U, D, OU, OD
    requests: int  # 12 бит: i-1 дүгээр бит = i давхрын биелээгүй дуудлага


START = State(1, IDLE, 0)  # q0


def bit(floor):
    return 1 << (floor - 1)


def above(s):
    return s.requests >> s.floor != 0


def below(s):
    return s.requests & (bit(s.floor) - 1) != 0


def is_open(s):
    return s.mode in (OPEN_UP, OPEN_DOWN)


def is_accept(s):
    """F: бүх дуудлага биелсэн, лифт зогсоо."""
    return s.mode == IDLE and s.requests == 0


def delta(s, symbol):
    """Шилжилтийн функц δ: Q x Σ -> Q."""
    if symbol != TICK:  # дуудлага бүртгэх
        if is_open(s) and symbol == s.floor:
            return s    # хаалга энэ давхарт нээлттэй байна
        return s._replace(requests=s.requests | bit(symbol))

    if s.mode == IDLE:
        if s.requests & bit(s.floor):
            return State(s.floor, OPEN_UP, s.requests & ~bit(s.floor))
        if above(s):
            return s._replace(mode=UP)
        if below(s):
            return s._replace(mode=DOWN)
        return s

    if is_open(s):  # хаалга хаагаад дараагийн чиглэлийг сонгоно
        if s.mode == OPEN_UP:
            mode = UP if above(s) else DOWN if below(s) else IDLE
        else:
            mode = DOWN if below(s) else UP if above(s) else IDLE
        return s._replace(mode=mode)

    if not (above(s) if s.mode == UP else below(s)):  # зөвхөн хүрэхгүй төлөвт
        return s._replace(mode=IDLE)
    floor = s.floor + (1 if s.mode == UP else -1)  # нэг давхар явна
    if s.requests & bit(floor):
        mode = OPEN_UP if s.mode == UP else OPEN_DOWN
        return State(floor, mode, s.requests & ~bit(floor))
    return State(floor, s.mode, s.requests)


def eta(s, floor):
    """Шинэ дуудлага ирэхгүй бол floor давхарт хаалга нээх хүртэлх алхам."""
    s = delta(s, floor)
    steps = 0
    while not (is_open(s) and s.floor == floor):
        s = delta(s, TICK)
        steps += 1
    return steps


class Building:
    """4 лифтний үржвэр автомат ба гадна дуудлага хуваарилагч."""

    def __init__(self):
        self.lifts = [START] * LIFTS
        self.hall = {}  # давхар -> хариуцсан лифтний индекс

    def hall_call(self, floor):
        if floor in self.hall:
            return self.hall[floor]
        k = min(range(LIFTS), key=lambda i: (
            eta(self.lifts[i], floor),
            bin(self.lifts[i].requests).count("1"),
            i))
        self.lifts[k] = delta(self.lifts[k], floor)
        if not (is_open(self.lifts[k]) and self.lifts[k].floor == floor):
            self.hall[floor] = k
        return k

    def car_call(self, k, floor):
        self.lifts[k] = delta(self.lifts[k], floor)

    def tick(self):
        self.lifts = [delta(s, TICK) for s in self.lifts]
        for floor, k in list(self.hall.items()):
            s = self.lifts[k]
            if is_open(s) and s.floor == floor:
                del self.hall[floor]

    def done(self):
        return all(is_accept(s) for s in self.lifts)

    def draw(self):
        icon = {IDLE: "[ - ]", UP: "[ ^ ]", DOWN: "[ v ]",
                OPEN_UP: "[< >]", OPEN_DOWN: "[< >]"}
        lines = ["давхар    " + "".join(f"  L{k + 1}  " for k in range(LIFTS))]
        for f in range(FLOORS, 0, -1):
            cells = "".join(
                f"{icon[s.mode]:^6}" if s.floor == f else "  .   "
                for s in self.lifts)
            mark = "*" if f in self.hall else " "
            lines.append(f"  {f:>2} {mark}    {cells}")
        for k, s in enumerate(self.lifts):
            wait = [f for f in range(1, FLOORS + 1) if s.requests & bit(f)]
            lines.append(f"L{k + 1}: q = ({s.floor}, {s.mode}, {wait})")
        return "\n".join(lines)


def parse_floor(text):
    n = int(text)
    if not 1 <= n <= FLOORS:
        raise ValueError
    return n


def interactive():
    b = Building()
    print("Командууд:  h 7  = 7 давхраас дуудах")
    print("            c 2 11 = 2-р лифт дотроос 11 давхар сонгох")
    print("            Enter = нэг алхам,  q = гарах")
    while True:
        print("\n" + b.draw())
        try:
            parts = input("> ").split()
        except EOFError:
            return
        try:
            if not parts:
                b.tick()
            elif parts[0] == "q":
                return
            elif parts[0] == "h" and len(parts) == 2:
                floor = parse_floor(parts[1])
                print(f"{floor} давхар -> L{b.hall_call(floor) + 1}")
            elif parts[0] == "c" and len(parts) == 3:
                k = int(parts[1])
                if not 1 <= k <= LIFTS:
                    raise ValueError
                b.car_call(k - 1, parse_floor(parts[2]))
            else:
                raise ValueError
        except ValueError:
            print("Буруу команд. Лифт 1-4, давхар 1-12.")


def demo():
    b = Building()
    # алхам -> тухайн алхмын өмнө ирэх үйлдлүүд
    script = {
        0: [("h", 7)],
        1: [("h", 12)],
        3: [("h", 3)],
        9: [("c", 0, 10), ("c", 1, 1)],
        12: [("h", 5)],
    }
    step = 0
    while step <= max(script) or not b.done():
        for action in script.get(step, []):
            if action[0] == "h":
                k = b.hall_call(action[1])
                print(f"алхам {step}: гадна дуудлага {action[1]} -> L{k + 1}")
            else:
                b.car_call(action[1], action[2])
                print(f"алхам {step}: L{action[1] + 1} дотроос {action[2]}")
        b.tick()
        step += 1
        status = "  ".join(f"L{k + 1}:{s.floor:>2} {s.mode:<2}"
                           for k, s in enumerate(b.lifts))
        print(f"{step:>3} | {status}")
    print(f"Бүх дуудлага {step} алхамд биелэв.")


def test():
    """Нэг лифтний хүрч болох бүх төлөвийг BFS-ээр шалгана."""
    sigma = list(range(1, FLOORS + 1)) + [TICK]
    seen, queue = {START}, deque([START])
    while queue:
        s = queue.popleft()
        for a in sigma:
            n = delta(s, a)
            assert 1 <= n.floor <= FLOORS
            if n not in seen:
                seen.add(n)
                queue.append(n)
    for s in seen:
        if s.mode == UP:
            assert above(s)
        if s.mode == DOWN:
            assert below(s)
        if is_open(s):
            assert not s.requests & bit(s.floor)

    # δ нь Q x Σ дээр бүрэн тодорхойлогдсон эсэх
    modes = (IDLE, UP, DOWN, OPEN_UP, OPEN_DOWN)
    for f in range(1, FLOORS + 1):
        for m in modes:
            for r in range(2 ** FLOORS):
                for a in sigma:
                    n = delta(State(f, m, r), a)
                    assert 1 <= n.floor <= FLOORS and n.mode in modes
                    assert 0 <= n.requests < 2 ** FLOORS
    print("δ бүх Q x Σ дээр тодорхойлогдсон")

    # Амьд чанар: дуудлага нэмэгдэхгүй бол төлөв бүр F-д хүрнэ
    dist = {s: 0 for s in seen if is_accept(s)}
    for s in seen:
        path = []
        while s not in dist:
            path.append(s)
            assert len(path) <= 100, "мөчлөг илэрлээ"
            s = delta(s, TICK)
        d = dist[s]
        for p in reversed(path):
            d += 1
            dist[p] = d

    print(f"|Σ| = {len(sigma)}")
    print(f"|Q| (онолын) = {FLOORS * 5 * 2 ** FLOORS}")
    print(f"хүрч болох төлөв = {len(seen)}")
    print(f"шалгасан шилжилт = {len(seen) * len(sigma)}")
    print(f"хүлээн авах төлөв = {sum(map(is_accept, seen))}")
    print(f"F-д хүрэх хамгийн урт зам = {max(dist.values())} алхам")

    # Системийн санамсаргүй туршилт
    import random
    rng = random.Random(1)
    for _ in range(500):
        b = Building()
        called = set()
        for _ in range(100):
            if rng.random() < 0.4:
                f = rng.randint(1, FLOORS)
                if rng.random() < 0.5:
                    b.hall_call(f)
                else:
                    b.car_call(rng.randrange(LIFTS), f)
            b.tick()
        for _ in range(100):
            b.tick()
        assert b.done() and not b.hall
    print("500 санамсаргүй туршилт амжилттай")
    print("БҮХ ШАЛГАЛТ АМЖИЛТТАЙ")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    {"demo": demo, "test": test}.get(mode, interactive)()
