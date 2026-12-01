"""Bird Family's standalone desktop webcam game."""

from __future__ import annotations

from array import array
import json
import math
import os
from pathlib import Path
import sys
from threading import Condition, Thread
from time import monotonic
from uuid import uuid4

import cv2
import numpy as np
import pygame

from courses import COURSES
from hud import Hud
from landscape import draw_title
from scenery import draw_scenery
from tracking import Tracker
from visuals import draw_world


ASSETS = Path(__file__).resolve().parent / "assets"
COURSE_LIMIT = 0.30
FLIGHT_SPEED = 0.155
PICKUP_RADIUS = 0.038
HOME_RADIUS = 0.042
WIND_RADIUS = 0.044
MACOS = sys.platform == "darwin"


class Records:
    """Keep locally saved course times separate for practice and live play."""

    def __init__(self, path=None):
        if path is None:
            if MACOS:
                data = Path.home() / "Library" / "Application Support"
            else:
                data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
            path = data / "Bird Family" / "times.json"
        self.path = Path(path)
        self.times = {}
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(saved, dict):
            return
        for mode in ("camera", "practice"):
            for course in COURSES:
                seconds = saved.get(f"{mode}:{course.key}")
                if (type(seconds) in (int, float) and 0 < seconds < 100000):
                    self.times[mode, course.key] = float(seconds)

    def submit(self, mode, key, seconds):
        if seconds >= self.times.get((mode, key), math.inf):
            return False
        self.times[mode, key] = seconds
        temporary = self.path.with_suffix(f".{uuid4().hex}.tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            values = {f"{mode}:{key}": time for (mode, key), time in self.times.items()}
            temporary.write_text(json.dumps(values, indent=2), encoding="utf-8")
            temporary.replace(self.path)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        return True


class CameraFeed:
    """Read the webcam off the UI thread so driver delays never freeze the menu."""

    def __init__(self):
        self.condition = Condition()
        self.camera = None
        self.request = 0
        self.closed = False
        self.sample = (0.0, None, "")
        Thread(target=self._read, name="Bird Family webcam", daemon=True).start()

    def select(self, camera):
        with self.condition:
            self.camera = camera
            self.request += 1
            self.sample = (0.0, None, "Opening camera…" if camera is not None else "")
            self.condition.notify()

    def latest(self):
        with self.condition:
            return self.sample

    def close(self):
        with self.condition:
            self.closed = True
            self.request += 1
            self.condition.notify()

    def _read(self):
        previous = 0
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.request != previous)
                if self.closed:
                    return
                camera, previous = self.camera, self.request
            if camera is None:
                continue

            backends = (cv2.CAP_AVFOUNDATION,) if MACOS else (cv2.CAP_DSHOW, cv2.CAP_MSMF)
            for backend in backends:
                capture = cv2.VideoCapture()
                try:
                    if not capture.open(camera, backend):
                        continue
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)
                    failures = 0
                    while previous == self.request:
                        ok, frame = capture.read()
                        if not ok or frame is None:
                            failures += 1
                            if failures >= 8:
                                break
                            with self.condition:
                                self.condition.wait(timeout=0.04)
                            continue
                        failures = 0
                        with self.condition:
                            if previous == self.request:
                                self.sample = (monotonic(), frame, "")
                except cv2.error:
                    pass
                finally:
                    capture.release()
                if previous != self.request:
                    break

            with self.condition:
                if previous == self.request:
                    settings = "macOS Camera settings" if MACOS else "Windows camera access"
                    self.sample = (0.0, None, f"Check {settings} or press C to switch cameras.")


def practice_frame(course=COURSES[0]):
    """An explicitly simulated desk for rehearsing the mission."""
    rows, cols = 720, 1280
    frame = np.empty((rows, cols, 3), dtype=np.uint8)
    for row in range(rows):
        light = int(14 * row / rows)
        frame[row, :] = (43 + light, 64 + light, 58 + light)
    desk = np.array([[120, 99], [1160, 99], [1279, 720], [0, 720]], dtype=np.int32)
    table, stripe = {
        "cedar": ((108, 142, 123), (95, 125, 110)),
        "river": ((122, 134, 108), (107, 120, 97)),
        "ridge": ((102, 123, 157), (92, 109, 141)),
    }[course.key]
    cv2.fillConvexPoly(frame, desk, table, cv2.LINE_AA)
    for y in (220, 320, 430, 540, 644):
        x = round(120 * (720 - y) / 621)
        cv2.line(frame, (x, y), (cols - x, y - 4), stripe, 2, cv2.LINE_AA)

    photo = cv2.imread(str(ASSETS / "marker.png"))
    if photo is None:
        raise FileNotFoundError("The Bird Family tracking marker is missing.")
    photo = cv2.resize(photo, (400, 400), interpolation=cv2.INTER_AREA)
    source = np.float32([[0, 0], [399, 0], [399, 399], [0, 399]])
    corners = np.float32([[515, 224], [758, 228], [784, 423], [490, 419]])
    matrix = cv2.getPerspectiveTransform(source, corners)
    cv2.fillConvexPoly(frame, (corners + [7, 9]).astype(np.int32), (70, 89, 74), cv2.LINE_AA)
    cv2.warpPerspective(photo, matrix, (cols, rows), dst=frame, borderMode=cv2.BORDER_TRANSPARENT)
    return frame


def move_towards(origin, goal, distance):
    dx, dy = goal[0] - origin[0], goal[1] - origin[1]
    length = math.hypot(dx, dy)
    if length <= distance:
        return goal
    return origin[0] + dx * distance / length, origin[1] + dy * distance / length


class Flight:
    def __init__(self, course):
        self.course = course
        self.reset()

    def reset(self):
        self.mother = self.course.home
        self.heading = (0.0, 1.0)
        self.chicks = [self.course.chick_position(i, 0) for i in range(len(self.course.perches))]
        self.waiting = [True] * len(self.chicks)
        self.flock = []
        self.target = None
        self.seek_chick = None
        self.seconds = 0.0
        self.wind_rings = list(self.course.boosts)
        self.tailwind = 0.0
        self.sparks = []
        self.complete = False

    @property
    def returning(self):
        return len(self.flock) == len(self.chicks)

    def advance(self, dt, direction=(0, 0)):
        self.seconds += dt
        self.tailwind = max(0, self.tailwind - dt)
        speed = FLIGHT_SPEED * (1.57 if self.tailwind > 0 else 1.0)
        self.sparks = [(x, y, age+dt, color) for x, y, age, color in self.sparks if age + dt < .52]
        if self.course.roam:
            for i, waiting in enumerate(self.waiting):
                if waiting:
                    self.chicks[i] = self.course.chick_position(i, self.seconds)
        if direction != (0, 0):
            distance = math.hypot(*direction)
            self.target = None
            self.seek_chick = None
            goal = tuple(max(-COURSE_LIMIT, min(COURSE_LIMIT, v + d * speed * dt / distance))
                         for v, d in zip(self.mother, direction))
        else:
            if self.seek_chick is not None:
                self.target = self.chicks[self.seek_chick]
            goal = self.target

        if goal is not None:
            new = move_towards(self.mother, goal, speed * dt)
            dx, dy = new[0] - self.mother[0], new[1] - self.mother[1]
            length = math.hypot(dx, dy)
            if length > 0:
                self.heading = dx / length, dy / length
            self.mother = new
            if new == goal:
                self.target = None

        for i, perch in enumerate(self.chicks):
            if self.waiting[i] and math.dist(self.mother, perch) <= PICKUP_RADIUS:
                self.flock.append(i)
                self.waiting[i] = False
                self.sparks.append((*perch, 0.0, (251, 221, 146)))
                if self.seek_chick == i:
                    self.seek_chick = self.target = None

        for ring in self.wind_rings[:]:
            if math.dist(self.mother, ring) <= WIND_RADIUS:
                self.wind_rings.remove(ring)
                self.tailwind = 2.8
                self.sparks.append((*ring, 0.0, (154, 234, 247)))

        for i, chick in enumerate(self.flock):
            dx, dy = self.heading
            side = (-1 if i % 2 == 0 else 1) * (0.025 + (i // 2) * 0.009)
            back = 0.045 + (i // 2) * 0.029
            goal = (self.mother[0] - back * dx + side * dy, self.mother[1] - back * dy - side * dx)
            self.chicks[chick] = move_towards(self.chicks[chick], goal, speed * 1.9 * dt)

        home = self.course.home
        if self.returning and math.dist(self.mother, home) <= HOME_RADIUS:
            self.complete = True
            self.mother = home
            self.target = None
            for i, chick in enumerate(self.flock):
                angle = math.tau * i / len(self.flock)
                self.chicks[chick] = (home[0] + math.sin(angle) * 0.061, home[1] - math.cos(angle) * 0.057)


class Demo:
    def __init__(self):
        self.hud = Hud()
        self.tracker = Tracker()
        self.course = COURSES[0]
        self.flight = Flight(self.course)
        self.records = Records()
        self.new_record = False
        self.feed = CameraFeed()
        self.phase = "briefing"
        self.mode = None
        self.camera_index = 0
        self.frame = None
        self.pose = None
        self.sample_time = 0.0
        self.stable_since = None
        self.view = pygame.Rect(0, 0, 1, 1)
        self.camera_image = None
        self.camera_status = ""
        self.buttons = {}
        self.sounds = make_sounds()

    def act(self, name):
        if name.startswith("map:") and self.phase == "briefing":
            key = name.split(":", 1)[1]
            self.course = next(course for course in COURSES if course.key == key)
            self.flight = Flight(self.course)
        elif name in ("start", "retry_camera"):
            self.mode, self.phase = "camera", "scanning"
            self._reset_view()
            self.feed.select(self.camera_index)
        elif name == "practice":
            self.feed.select(None)
            self.mode, self.phase = "practice", "flying"
            self._reset_view()
            self.flight.reset()
            self._receive(practice_frame(self.course))
            if self.pose is None:
                raise RuntimeError("The practice marker could not be detected.")
        elif name == "menu":
            self.mode, self.phase = None, "briefing"
            self.feed.select(None)
            self._reset_view()
        elif name == "pause" and self.phase == "flying":
            self.phase = "paused"
        elif name == "resume" and self.phase == "paused":
            self.phase = "flying"
        elif name == "restart":
            self.flight.reset()
            self.phase = "flying"

    def _reset_view(self):
        self.tracker = Tracker()
        self.frame = self.pose = self.camera_image = None
        self.sample_time = 0.0
        self.stable_since = None

    def _receive(self, frame):
        self.frame = frame
        self.pose = self.tracker.update(frame)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame.shape[:2]
        self.camera_image = pygame.image.frombytes(rgb.tobytes(), (w, h), "RGB")

    def tick(self, dt, direction=(0, 0)):
        now = monotonic()
        if self.mode == "camera":
            timestamp, frame, status = self.feed.latest()
            self.camera_status = status
            if frame is not None and now - timestamp < 0.7:
                if timestamp != self.sample_time:
                    self.sample_time = timestamp
                    self._receive(frame)
            else:
                if self.pose is not None:
                    self.tracker.update(None)
                self.pose = None
                self.camera_image = None

            if self.phase == "scanning":
                if self.pose is None:
                    self.stable_since = None
                elif self.stable_since is None:
                    self.stable_since = now
                elif now - self.stable_since >= 0.45:
                    self.flight.reset()
                    self.phase = "flying"

        if self.phase != "flying" or self.pose is None:
            return
        before = len(self.flight.flock)
        wind = len(self.flight.wind_rings)
        self.flight.advance(dt, direction)
        after = len(self.flight.flock)
        if after > before and self.sounds:
            self.sounds[after - 1].play()
        if len(self.flight.wind_rings) < wind and self.sounds:
            self.sounds[-2].play()
        if self.flight.complete:
            self.phase = "complete"
            self.new_record = self.records.submit(self.mode, self.course.key, self.flight.seconds)
            if self.sounds:
                self.sounds[-1].play()

    def _project(self, points):
        h, w = self.frame.shape[:2]
        return self.pose.project(points) * (self.view.width / w, self.view.height / h) + self.view.topleft

    def click(self, point):
        for name, hitbox in self.buttons.items():
            if hitbox.collidepoint(point):
                self.act(name)
                return
        if self.phase != "flying" or self.pose is None or not self.view.collidepoint(point):
            return

        goals = [(i, self.flight.chicks[i]) for i, waiting in enumerate(self.flight.waiting) if waiting]
        goals.extend((None, ring) for ring in self.flight.wind_rings)
        if self.flight.returning:
            goals.append((None, self.course.home))
        nearest = None
        distance = max(19, min(44, self.view.width * 0.035))
        for goal, pixel in zip(goals, self._project([(x, y, .069 if i is not None else .008) for i, (x, y) in goals])):
            offset = math.dist(point, pixel)
            if offset < distance:
                distance, nearest = offset, goal
        if nearest is not None:
            self.flight.seek_chick, self.flight.target = nearest
            return

        h, w = self.frame.shape[:2]
        hit = self.pose.ray_to_floor(((point[0] - self.view.x) * w / self.view.width,
                                      (point[1] - self.view.y) * h / self.view.height))
        if hit is not None and all(abs(n) <= COURSE_LIMIT for n in hit):
            self.flight.seek_chick = None
            self.flight.target = hit

    def draw(self, surface):
        now = monotonic()
        if self.phase == "briefing":
            draw_title(surface, self.course.key, now)
        else:
            surface.fill((15, 35, 32))
        if self.phase != "briefing" and self.camera_image is not None:
            self.view = self.camera_image.get_rect().fit(surface.get_rect())
            self.view.center = surface.get_rect().center
            surface.blit(pygame.transform.smoothscale(self.camera_image, self.view.size), self.view)
        if self.pose is not None and self.phase in ("flying", "paused", "complete"):
            game = self.flight
            surface.set_clip(self.view)
            draw_scenery(surface, self._project, self.course)
            draw_world(surface, self._project, home=self.course.home, mother=game.mother, heading=game.heading,
                       chicks=game.chicks, waiting=game.waiting, returning=game.returning,
                       target=game.target, now=now, wind_rings=game.wind_rings, sparks=game.sparks)
            surface.set_clip(None)

        status = ""
        if self.phase == "scanning" or (self.mode == "camera" and self.pose is None):
            status = self.camera_status or (
                "Hold the marker still to start." if self.pose is not None else
                "Show the whole printed marker to the camera. Hold steady."
            )
        elif self.phase == "flying":
            goals = [self.course.home] if self.flight.returning else [
                chick for chick, waiting in zip(self.flight.chicks, self.flight.waiting) if waiting]
            if self.mode == "camera" and any(
                not np.isfinite(point).all() or not self.view.collidepoint(*point)
                for point in self._project([(x, y, .035) for x, y in goals])
            ):
                status = "Pull the marker back or center it to bring the course into view."
            elif self.flight.returning:
                status = "Tap the glowing nest to reunite the flock."
            elif self.course.boosts and self.flight.seconds < 7:
                status = "Fly through a blue ring to catch a tailwind."
            elif self.course.roam and self.flight.seconds < 7:
                status = "Click a roaming chick to follow it."
        self.buttons = self.hud.draw(
            surface, phase=self.phase, tracked=self.pose is not None, count=len(self.flight.flock),
            seconds=self.flight.seconds, status=status, course=self.course, records=self.records.times,
            mode=self.mode, boosts=len(self.course.boosts)-len(self.flight.wind_rings),
            boost_active=self.flight.tailwind > 0, record=self.new_record,
            camera_ready=self.camera_image is not None or self.camera_status.startswith("Opening"),
        )


def make_sounds():
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1)
    except pygame.error:
        return []
    sounds = []
    scales = [(523 * 2 ** (i / 8),) for i in range(max(len(course.perches) for course in COURSES))]
    for notes in scales + [(784, 1175), (523, 659, 784, 1046)]:
        samples = array("h")
        for note in notes:
            for i in range(2350):
                fade = min(i / 140, 1) * (1 - i / 2350) ** 2
                samples.append(int(6200 * fade * math.sin(i * 2 * math.pi * note / 22050)))
        sounds.append(pygame.mixer.Sound(buffer=samples.tobytes()))
    return sounds


def run():
    pygame.display.init()
    pygame.font.init()
    edition = "macOS Edition" if MACOS else "Windows Edition"
    pygame.display.set_caption(f"Bird Family · The Way Home | {edition}")
    display = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    demo = Demo()
    try:
        if "--smoke-test" in sys.argv:
            for course in COURSES:
                demo.act("menu")
                demo.act("map:" + course.key)
                demo.act("practice")
                demo.draw(display)
                pygame.display.flip()
            return
        if "--practice" in sys.argv:
            demo.act("practice")
        running = True
        while running:
            dt = min(clock.tick(60) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE and (event.w < 800 or event.h < 480):
                    display = pygame.display.set_mode((max(800, event.w), max(480, event.h)), pygame.RESIZABLE)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    demo.click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if demo.phase == "briefing" and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        index = COURSES.index(demo.course) + (1 if event.key == pygame.K_RIGHT else -1)
                        demo.act("map:" + COURSES[index % len(COURSES)].key)
                    elif demo.phase == "briefing" and event.key in (pygame.K_RETURN, pygame.K_p):
                        demo.act("start" if event.key == pygame.K_RETURN else "practice")
                    elif event.key == pygame.K_ESCAPE:
                        if demo.phase == "paused":
                            demo.act("resume")
                        elif demo.phase == "flying":
                            demo.act("pause")
                        elif demo.phase in ("scanning", "complete"):
                            demo.act("menu")
                    elif event.key == pygame.K_c and demo.mode == "camera":
                        demo.camera_index = (demo.camera_index + 1) % 3
                        demo._reset_view()
                        demo.feed.select(demo.camera_index)
            keys = pygame.key.get_pressed()
            direction = (int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
                         int(keys[pygame.K_w] or keys[pygame.K_UP]) - int(keys[pygame.K_s] or keys[pygame.K_DOWN]))
            demo.tick(dt, direction)
            demo.draw(display)
            pygame.display.flip()
    finally:
        demo.feed.close()
        pygame.quit()


if __name__ == "__main__":
    run()
