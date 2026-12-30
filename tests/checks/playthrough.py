"""Plays the whole game, from the title screen to the credits, and checks every picture on the way.

Samus gets help: health and missiles are topped up, Metroids that grab her are pulled off, and she is
steered, through walls where that is shorter. Everything else happens because the game does it: doors
are shot open, items picked up, lifts ridden, bosses killed, and the escape leads to the ending.
"""
import heapq
from collections import Counter
from functools import cache
from typing import NamedTuple

from harness.config import OUTPUT
from harness.emulator import Button
from harness.enemies import EnemyWatcher
from harness.game import JUMPING, NORMAL_PLAY, ON_LIFT, PLAYING, Game
from harness.ram import (
    DOOR_DELAY,
    DOOR_STATUS,
    ENEMY_SLOTS,
    ENEMY_STATUS,
    ENEMY_TYPE,
    ENEMY_X,
    ENEMY_Y,
    ENERGY_TANKS,
    ESCAPE_TIMER_HIGH,
    GAME_MODE,
    GEAR,
    IN_AREA,
    ITEM_TOUCHED,
    KRAID_STATUE,
    LIFT_STATUS,
    LIFT_Y,
    MAIN_ROUTINE,
    MAP_X,
    MAP_Y,
    MAX_MISSILES,
    MISSILES,
    MISSILES_SELECTED,
    MOTHER_BRAIN_STATUS,
    PPU_CONTROL,
    RIDLEY_STATUE,
    SAMUS_ACTION,
    SAMUS_NAMETABLE,
    SAMUS_X,
    SAMUS_Y,
    SCROLL_DIRECTION,
    SCROLL_X,
    SCROLL_Y,
    TITLE_ROUTINE,
    UNIQUE_ITEMS,
    enemy,
)
from harness.result import Result
from harness.rooms import AREA_BY_GAME_NUMBER, ITEM_DOOR, ITEM_POWER_UP, LEFT, RIGHT, Area, special_items
from harness.screen import PictureChecker
from harness.world import SCREENS, can_scroll_vertically, room_at, room_number

from checks.bosses import buttons_against_kraid_and_ridley

_ITEM_NAMES = ('bomb', 'high jump', 'long beam', 'screw attack', 'morph ball', 'varia', 'wave beam', 'ice beam',
               'energy tank', 'missiles')
_ITEMS_IN_THE_GAME = 37
_ICE_BEAM = 0x80
_BRAIN_DEAD = 10
_NO_TIMER = 0xFF
_THE_END = 29                   # title routine of the last screen
_ENDING_FRAMES = 12_000
_TROUBLE = 'stuck', 'no way', 'MISSED', 'not reached', 'NOT REACHED'


class Item(NamedTuple):
    screen: tuple
    position: int               # block row and column in the room, four bits each
    name: str


# --- finding the way ---
class Step(NamedTuple):
    screen: tuple
    how: str                    # 'door', 'sideways' or 'vertical'


@cache
def _hidden_doors(area):
    """doors that are placed on the map instead of in the room, as (x, y, side)"""
    return {(x, y, RIGHT if thing[1] >> 4 == 0xA else LEFT) for x, y, things in special_items(area)
            for thing in things if thing[0] == ITEM_DOOR and thing[1] >> 4 in (0xA, 0xB)}


def _ways_out(area, screen):
    """(cost, step) for every neighboring screen that can be reached"""
    x, y = screen
    here = room_at(area, x, y)
    scrolls = can_scroll_vertically(area, room_number(x, y))
    for side in (LEFT, RIGHT):
        target = x + side, y
        if target not in SCREENS[area]:
            continue
        there = room_at(area, *target)
        if side in here.doors or -side in there.doors or {(x, y, side), (*target, -side)} & _hidden_doors(area):
            yield 3, Step(target, 'door')
        elif ((not scrolls or here.is_solid_rock)
              and (not can_scroll_vertically(area, room_number(*target)) or there.is_solid_rock)):
            yield 8 if there.is_solid_rock else 2, Step(target, 'sideways')      # some rock can be shot away
    if not scrolls or here.is_solid_rock:
        return
    for step in (-1, 1):
        target = x, y + step
        if target not in SCREENS[area]:
            continue
        there = room_at(area, *target)
        passage = here.open_top or there.open_bottom if step < 0 else here.open_bottom or there.open_top
        if passage and not there.is_solid_rock and can_scroll_vertically(area, room_number(*target)):
            yield 1, Step(target, 'vertical')


def _route(area, start, goal):
    """the cheapest list of steps, or None"""
    queue, came_from = [(0, start, None, None)], {}
    while queue:
        cost, screen, previous, how = heapq.heappop(queue)
        if screen in came_from:
            continue
        came_from[screen] = previous, how
        if screen == goal:
            steps = []
            while screen != start:
                previous, how = came_from[screen]
                steps.append(Step(screen, how))
                screen = previous
            return steps[::-1]
        for extra, step in _ways_out(area, screen):
            if step.screen not in came_from:
                heapq.heappush(queue, (cost + extra, step.screen, screen, step.how))
    return None


class Playthrough:
    def __init__(self):
        self.game = Game()
        self.memory = self.game.memory
        self.checker = PictureChecker(self.game, 'playthrough')
        self._watcher = EnemyWatcher(self.game)
        self.count = Counter()
        self.notes = []

    def note(self, *words):
        self.notes.append(' '.join(map(str, (self.count['frames'], *words))))

    # --- one picture ---
    def tick(self, *buttons):
        if self.memory[GAME_MODE] == PLAYING:
            self._help_samus()
        self.game.run(1, *buttons)
        self.count['frames'] += 1
        if not self.game.tall_on:
            self._watcher.lose_track()
            return
        camera = self.game.camera()
        self.checker.check(camera)
        for sighting in self._watcher.look(camera):
            if sighting.what == 'appeared' or sighting.what == 'vanished' and sighting.enemy.status == 1:
                self.count[sighting.what] += 1
                self.note(sighting)

    def _help_samus(self):
        memory = self.memory
        self.game.stay_healthy()
        if memory[MAX_MISSILES]:
            memory[MISSILES] = memory[MAX_MISSILES]
        if self.area != Area.TOURIAN:
            return
        for slot in ENEMY_SLOTS:                                    # pull off Metroids
            if (memory[enemy(ENEMY_STATUS, slot)] and memory[enemy(ENEMY_TYPE, slot)] < 2
                    and abs(memory[enemy(ENEMY_X, slot)] - memory[SAMUS_X]) < 20
                    and abs(memory[enemy(ENEMY_Y, slot)] - memory[SAMUS_Y]) < 28):
                memory[enemy(ENEMY_STATUS, slot)] = 0
                self.count['metroids pulled off'] += 1

    # --- where is Samus? ---
    @property
    def area(self):
        return AREA_BY_GAME_NUMBER[self.memory[IN_AREA] & 15]

    @property
    def in_shaft(self):
        return self.memory[SCROLL_DIRECTION] < 2

    @property
    def screen(self):
        memory = self.memory
        x, y, direction = memory[MAP_X], memory[MAP_Y], memory[SCROLL_DIRECTION]
        on_second = (memory[SAMUS_NAMETABLE] ^ memory[PPU_CONTROL]) & 1
        if self.in_shaft:
            return x, y - (direction == 1 and memory[SCROLL_Y] != 0) + on_second
        return x - (direction == 3 and memory[SCROLL_X] != 0) + on_second, y

    # --- moving ---
    def hold(self, y=None):
        self.game.hold_height(y)
        self.game.keep_running()

    def wait_until_free(self):
        """let fanfares, doors and lifts finish"""
        memory = self.memory
        for _ in range(900):
            waiting = memory[MAIN_ROUTINE] != NORMAL_PLAY or memory[DOOR_STATUS] or memory[DOOR_DELAY]
            if not waiting or memory[GAME_MODE] != PLAYING:
                break
            self.tick()

    def go_sideways(self, column, y=112, limit=700, x=None):
        """run until Samus is in this map column, and at pixel x if given"""
        self.game.through_walls(True)
        last, unchanged = None, 0
        for _ in range(limit):
            here, samus_x = self.screen[0], self.memory[SAMUS_X]
            if here == column and (x is None or abs(samus_x - x) <= 2):
                return True
            to_the_right = here < column or here == column and samus_x < (x or 0)
            self.hold(y)
            self.tick(Button.RIGHT if to_the_right else Button.LEFT)
            now = self.screen[0], self.memory[SAMUS_X]
            unchanged = unchanged + 1 if now == last else 0
            last = now
            if unchanged > 25:
                return False
        return False

    def go_vertically(self, row, y=112, limit=900):
        """fly up or down the shaft to this map row and pixel y"""
        self.game.through_walls(True)
        for _ in range(limit):
            here, samus_y = self.screen[1], self.memory[SAMUS_Y]
            if here == row and abs(samus_y - y) <= 4:
                return True
            speed = 4 if here != row or abs(samus_y - y) > 12 else 1
            down = here < row or here == row and samus_y < y
            self.game.set_flight(0, speed if down else -speed)
            self.memory[SAMUS_X] = 88 if self.memory[LIFT_STATUS] else 128       # not into the lift
            self.tick(Button.A)
        return False

    def go_through_door(self, side):
        """shoot the door on this side open and walk through"""
        memory, start = self.memory, self.screen
        ahead = Button.RIGHT if side == RIGHT else Button.LEFT
        near_door = 200 if side == RIGHT else 56
        if not self.in_shaft:
            self.go_sideways(start[0], 112, 300, x=near_door)
        self.game.through_walls(False)
        for frame in range(700):
            memory[MISSILES_SELECTED] = memory[MAX_MISSILES] > 0 and frame > 70     # after 70 frames it must be a red door
            closed = memory[DOOR_STATUS] == 0
            if closed and memory[DOOR_DELAY]:
                self.tick(ahead)
                continue
            if closed:
                self.hold(112)
                if frame < 3:
                    memory[SAMUS_X] = near_door
            self.tick(ahead, *([Button.B] if frame % 12 < 6 and closed else []))
            if self.screen != start and not (memory[DOOR_STATUS] or memory[DOOR_DELAY] or memory[SCROLL_X]):
                self.count['doors'] += 1
                self.wait_until_free()
                return True
        return False

    def go_to(self, goal):
        for _ in range(2):
            start = self.screen
            route = _route(self.area, start, goal)
            if route is None:
                self.note('no way from', start, 'to', goal)
                return False
            if all(self._take_step(step) for step in route):
                return True
        return False

    def _take_step(self, step):
        start, (x, y) = self.screen, step.screen
        if step.how == 'sideways':
            self.go_sideways(x)
        elif step.how == 'vertical':
            self.go_vertically(y)
        else:
            self.go_through_door(x - start[0])
        if self.screen != step.screen:
            self.note('stuck', step.how, 'from', start, 'to', step.screen, 'at', self.screen)
        return self.screen == step.screen

    # --- things to do ---
    def _belongings(self):
        return tuple(self.memory[address] for address in (GEAR, MAX_MISSILES, ENERGY_TANKS, UNIQUE_ITEMS))

    def take(self, item):
        """Stand next to the item, shoot what covers it, touch it. False when there is no way to its room."""
        if not self.go_to(item.screen):
            return False
        memory, before = self.memory, self._belongings()
        had_ice_beam = before[0] & _ICE_BEAM
        x, y = (item.position & 15) * 16 + 8, min(max((item.position >> 4) * 16 + 8, 24), 215)
        for attempt in range(5):
            from_the_left = attempt % 2 == 0
            self._shoot_free(item.screen, x, y, from_the_left)
            self._move_to(item.screen, x, y)
            for _ in range(12):
                self.hold(y)
                self.tick()
            self.wait_until_free()
            # The second ice beam changes nothing that can be counted.
            again = item.name == 'ice beam' and had_ice_beam and memory[ITEM_TOUCHED] == 0xFF and attempt > 0
            if self._belongings() != before or again:
                self.count['items'] += 1
                self.note('got', item)
                return True
        self.count['items missed'] += 1
        self.note('MISSED', item, 'at', self.screen, memory[SAMUS_X], memory[SAMUS_Y])
        return True

    def _shoot_free(self, screen, x, y, from_the_left):
        if self.in_shaft:
            self.go_vertically(screen[1], y)
        else:
            self.go_sideways(screen[0], y, 400, x=max(x - 40, 20) if from_the_left else min(x + 40, 236))
        for frame in range(120):
            self.hold(y)
            self.memory[MISSILES_SELECTED] = self.memory[MAX_MISSILES] > 0 and frame > 60
            turn = [Button.RIGHT if from_the_left else Button.LEFT] if frame == 0 else []
            self.tick(*([Button.B] if frame % 10 < 5 else []), *turn)

    def _move_to(self, screen, x, y):
        if not self.in_shaft:
            self.go_sideways(screen[0], y, 300, x=x)
            return
        self.game.through_walls(True)
        for _ in range(140):
            self.hold(y)
            if abs(self.memory[SAMUS_X] - x) < 3:
                break
            self.tick(Button.RIGHT if self.memory[SAMUS_X] < x else Button.LEFT)

    def take_all_items(self, area, except_at=()):
        """nearest first, but the morph ball before everything else"""
        items = [Item((x, y), thing[2], _ITEM_NAMES[thing[1] & 15]) for x, y, things in special_items(area)
                 for thing in things if thing[0] == ITEM_POWER_UP and (x, y) in SCREENS[area] and (x, y) not in except_at]
        second_try = []

        def distance(item):
            route = _route(self.area, self.screen, item.screen)
            return item.name != 'morph ball', item in second_try, 999 if route is None else len(route)

        while items:
            item = min(items, key=distance)
            items.remove(item)
            if self.take(item):
                continue
            if item in second_try:
                self.count['items missed'] += 1
                self.note('NOT REACHED', item)
            else:
                second_try.append(item)
                items.append(item)

    def ride_lift(self, screen, button):
        memory = self.memory
        if not self.go_to(screen):
            self.note('lift not reached', screen)
            return
        start = self.area
        if self.in_shaft:
            self.go_vertically(screen[1], 110)
        else:
            self.go_sideways(screen[0], 110, 300, x=128)
        self.game.through_walls(False)
        for frame in range(1500):
            riding = memory[SAMUS_ACTION] == ON_LIFT
            if not riding and frame < 40 and memory[LIFT_STATUS] == 1:
                memory[SAMUS_X], memory[SAMUS_Y] = 128, max(20, memory[LIFT_Y] - 20)
                self.hold()
            if not riding and frame == 40:
                memory[SAMUS_X] = 128
            push = frame > 20 and memory[SAMUS_ACTION] != ON_LIFT and self.area == start
            self.tick(*([button] if push else []))
            arrived = self.area != start and memory[SAMUS_ACTION] != ON_LIFT and memory[MAIN_ROUTINE] == NORMAL_PLAY
            if arrived or memory[GAME_MODE] != PLAYING:
                break
        self.count['lifts'] += 1
        self.note('lift from', start.name, 'to', self.area.name)

    def _kill_boss(self, screen, statue, fight):
        """fight(frame) plays one picture. The boss is dead when its statue is marked."""
        if not self.go_to(screen):
            self.note('boss room not reached', screen)
            return
        for frame in range(9000):
            if self.memory[statue]:
                self.count['bosses'] += 1
                self.note('boss dead at', screen, 'after', frame)
                break
            self.memory[MISSILES_SELECTED] = 1
            fight(frame)
        for _ in range(300):
            self.hold(120)
            self.tick()
        self.wait_until_free()

    def kill_kraid(self):
        def fight(frame):                                           # from the floor, jumping, the way it is meant to be done
            if frame == 0:
                self.game.through_walls(False)
                self.memory[SAMUS_X], self.memory[SAMUS_Y] = 56, 120
                self.memory[SAMUS_ACTION] = JUMPING
            self.tick(*buttons_against_kraid_and_ridley(frame, self.memory[SAMUS_X]))
        self._kill_boss((8, 29), KRAID_STATUE, fight)

    def kill_ridley(self):
        def fight(frame):                                           # hovering at his height, a bit up and down
            self.game.through_walls(True)
            boss_y = self.memory[ENEMY_Y] if self.memory[ENEMY_STATUS] else 120
            self.hold(min(max(boss_y + (frame // 40 % 9 - 4) * 6, 40), 190))
            samus_x = self.memory[SAMUS_X]
            move = [Button.RIGHT] if samus_x < 60 or frame % 90 < 2 else [Button.LEFT] if samus_x > 72 else []
            self.tick(*([Button.B] if frame % 8 < 4 else []), *move)
        self._kill_boss((17, 29), RIDLEY_STATUE, fight)

    def raise_the_bridge(self):
        """shoot both statues, which opens the way to Tourian"""
        self.go_to((4, 2))
        for frame in range(1500):
            self.hold(100 if frame % 300 < 150 else 130)
            self.memory[MISSILES_SELECTED] = frame // 100 % 2
            left = self.memory[SAMUS_X] > 120 or frame % 50 < 2
            self.tick(*([Button.LEFT] if left else []), *([Button.B] if frame % 10 < 5 else []))

    def kill_mother_brain(self):
        self.go_to((5, 11))
        self.go_to((2, 11))
        memory = self.memory
        for frame in range(12_000):
            self.game.through_walls(True)
            memory[MISSILES_SELECTED] = 1
            timer_runs = memory[ESCAPE_TIMER_HIGH] != _NO_TIMER
            if memory[MOTHER_BRAIN_STATUS] >= _BRAIN_DEAD or timer_runs and memory[MOTHER_BRAIN_STATUS] == 0:
                break
            in_front = self.screen[0] == 2 and memory[SCROLL_X] < 12
            self.hold(92 if frame % 700 < 350 else 104 if frame % 140 < 70 else 120)
            if in_front:
                memory[SAMUS_X] = min(memory[SAMUS_X], 160)
            self.tick(*([Button.LEFT] if not in_front or frame % 30 < 2 else []), *([Button.B] if frame % 8 < 4 else []))
        self.count['bosses'] += memory[ESCAPE_TIMER_HIGH] != _NO_TIMER
        for _ in range(400):
            self.hold(112)
            self.tick()

    def escape(self):
        self.go_through_door(LEFT)
        self.go_to((1, 3))
        self.ride_lift((1, 3), Button.UP)

    def watch_the_ending(self):
        """True if it runs to the last screen"""
        if self.memory[GAME_MODE] == PLAYING:
            return False
        self.game.run(_ENDING_FRAMES)
        return self.memory[TITLE_ROUTINE] == _THE_END

    def play(self):
        self.take_all_items(Area.BRINSTAR)
        self.ride_lift((22, 11), Button.DOWN)
        self.take_all_items(Area.NORFAIR)
        self.ride_lift((25, 22), Button.DOWN)
        behind_ridley = (15, 29)
        self.take_all_items(Area.RIDLEY, except_at=[behind_ridley])
        self.kill_ridley()
        self.take(Item(behind_ridley, 0x66, 'energy tank'))
        self.ride_lift((25, 24), Button.UP)
        self.ride_lift((22, 13), Button.UP)
        self.ride_lift((7, 18), Button.DOWN)
        self.take_all_items(Area.KRAID)
        self.kill_kraid()
        self.ride_lift((7, 20), Button.UP)
        self.raise_the_bridge()
        self.go_to((3, 2))
        self.ride_lift((3, 2), Button.DOWN)
        self.kill_mother_brain()
        self.escape()
        return self.watch_the_ending()


def check():
    run = Playthrough()
    finished = run.play()
    count, checker = run.count, run.checker
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / 'playthrough.log').write_text('\n'.join(run.notes) + '\n')
    problems = [note for note in run.notes if any(word in note for word in _TROUBLE)]
    return Result(
        finished and count['bosses'] == 3 and count['items'] == _ITEMS_IN_THE_GAME and not checker.wrong,
        f'{"title to credits" if finished else "NOT FINISHED"}: {count["frames"]} pictures, {checker.wrong} wrong, '
        f'{count["items"]} items, {count["bosses"]} bosses, {count["doors"]} doors; '
        f'{count["appeared"]} enemies popped in, {count["vanished"]} out (not a failure)',
        tuple(checker.details + problems))
