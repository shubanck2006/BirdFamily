"""Menu, camera guidance and flight HUD."""

from functools import lru_cache
from math import ceil

import pygame

from courses import COURSES
from landscape import thumbnail

CREAM = (255, 247, 225)
MUTED = (191, 204, 192)
INK = (17, 33, 33)
PANEL = (21, 41, 42)
EDGE = (76, 107, 101)
GOLD = (247, 199, 115)
MINT = (170, 235, 203)


class Hud:
    def __init__(self):
        pygame.font.init()
        self.surface = None
        self.scale = 1
        self.buttons = {}

    @staticmethod
    @lru_cache(maxsize=128)
    def _font(size, bold, serif):
        return pygame.font.SysFont("georgia" if serif else "segoeui", size, bold=bold)

    def _rect(self, x, y, w, h):
        return pygame.Rect(*(round(v * self.scale) for v in (x, y, w, h)))

    def _label(self, text, x, y, size, color=CREAM, *, bold=False, serif=False, right=False):
        font = self._font(max(10, round(size * self.scale)), bold, serif)
        image = font.render(text, True, color)
        self.surface.blit(image, (round(x * self.scale) - (image.get_width() if right else 0), round(y * self.scale)))

    def _panel(self, x, y, w, h, border=EDGE, fill=PANEL):
        box = self._rect(x, y, w, h)
        radius = max(3, round(12 * self.scale))
        pygame.draw.rect(self.surface, (9, 25, 26), box.move(0, max(1, round(4 * self.scale))),
                         border_radius=radius)
        pygame.draw.rect(self.surface, fill, box, border_radius=radius)
        pygame.draw.rect(self.surface, border, box, width=max(1, round(self.scale)), border_radius=radius)
        return box

    def _button(self, key, text, x, y, w, *, primary=False, h=42):
        box = self._rect(x, y, w, h)
        hovered = box.collidepoint(pygame.mouse.get_pos())
        color = ((255, 221, 153) if hovered else GOLD) if primary else ((53, 88, 81) if hovered else (32, 58, 57))
        radius = max(4, round(6 * self.scale))
        pygame.draw.rect(self.surface, color, box, border_radius=radius)
        pygame.draw.rect(self.surface, GOLD if primary else EDGE, box, width=1, border_radius=radius)
        self._label(text, x + 14, y + (h - 21) / 2, 15, INK if primary else CREAM, bold=True)
        self.buttons[key] = box

    def _wrap(self, message, x, y, width, *, size=15):
        font = self._font(max(10, round(size * self.scale)), False, False)
        line = ""
        for word in message.split():
            candidate = f"{line} {word}".strip()
            if line and font.size(candidate)[0] > width * self.scale:
                self._label(line, x, y, size, MUTED)
                y += size + 4
                line = word
            else:
                line = candidate
        if line:
            self._label(line, x, y, size, MUTED)

    def _shade(self):
        veil = pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)
        veil.fill((6, 18, 21, 135))
        self.surface.blit(veil, (0, 0))

    @staticmethod
    def _clock(seconds):
        whole = max(0, int(seconds))
        return f"{whole // 60:02d}:{whole % 60:02d}"

    def _menu(self, width, height, active, records):
        x, y = 48, max(55, (height - 560) * .36 + 54)
        self._label("THE WAY HOME", x + 4, y, 17, GOLD, bold=True)
        self._label("Bird Family", x + 2, y + 32, 78, (14, 29, 31), serif=True, bold=True)
        self._label("Bird Family", x, y + 28, 78, CREAM, serif=True, bold=True)
        self._label("Gather the chicks. Lead the flock home.", x + 4, y + 132, 20)
        self._button("start", "Play webcam AR", x + 4, y + 182, 179, primary=True, h=48)
        self._button("practice", "Practice", x + 196, y + 182, 111, h=48)
        self._label("Use the printed marker for webcam AR.", x + 4, y + 243, 14, MUTED)
        self._label("Practice uses a simulated desk.", x + 4, y + 264, 14, MUTED)

        margin, gap, card_height = 48, 16, 143
        card_width = (width - margin * 2 - gap * 2) / 3
        top = height - card_height - 35
        self._label("Choose a course", margin, top - 35, 18, CREAM, bold=True)
        for i, course in enumerate(COURSES):
            x = margin + (card_width + gap) * i
            selected = active == course
            hovered = self._rect(x, top, card_width, card_height).collidepoint(pygame.mouse.get_pos())
            box = self._panel(x, top, card_width, card_height, GOLD if selected else MINT if hovered else EDGE)
            picture = self._rect(x + 4, top + 4, card_width - 8, 72)
            self.surface.blit(thumbnail(course.key, picture.size), picture)
            if selected:
                pygame.draw.rect(self.surface, GOLD, self._rect(x + 4, top + 72, card_width - 8, 4))
            self._label(course.name, x + 14, top + 82, 19, serif=True, bold=True)
            self._label(f"{len(course.perches)} chicks  ·  {course.feature}", x + 14, top + 111, 13, MUTED)
            if best := records.get(("camera", course.key)):
                self._label(f"AR best {best:.1f}s", x + card_width - 14, top + 88, 12, GOLD, right=True)
            self.buttons["map:" + course.key] = box
        self._label("← / → Select course     Enter Play     P Practice", margin, height - 25, 13)

    def _scan(self, width, height, course, status, camera_ready):
        if camera_ready:
            cx, cy = width / 2, height / 2 - 30
            for sx in (-1, 1):
                for sy in (-1, 1):
                    corners = [(cx + sx*73, cy + sy*82), (cx + sx*99, cy + sy*82), (cx + sx*99, cy + sy*56)]
                    pygame.draw.lines(self.surface, GOLD, False, [(x*self.scale, y*self.scale) for x,y in corners],
                                      max(2, round(2*self.scale)))
        y = height - 179
        self._panel(26, y, 540, 154)
        self._label(course.name, 44, y + 12, 13, GOLD, bold=True)
        self._label("Find the nest marker" if camera_ready else "Webcam unavailable", 44, y + 31, 24, bold=True)
        self._wrap(status, 44, y + 64, 500)
        self._button("menu", "Back", 44, y + 104, 76, h=36)
        if not camera_ready:
            self._button("retry_camera", "Retry camera", 130, y + 104, 128, primary=True, h=36)
        self._button("practice", "Practice", 268 if not camera_ready else 130, y + 104, 114, h=36)

    def _flight(self, width, height, course, tracked, count, seconds, status, boosts, boost_active, mode):
        total = len(course.perches)
        self._panel(22, 18, 298, 106)
        self._label(course.name, 40, 28, 13, MINT, bold=True)
        self._label("Return to the nest" if count == total else "Gather the chicks", 40, 46, 23, bold=True)
        for i in range(total):
            dot = self._rect(41 + 22*i, 91, 12, 12)
            pygame.draw.circle(self.surface, GOLD if i < count else EDGE, dot.center, dot.width//2)
        self._label(f"{count} / {total}", 290, 84, 16, GOLD if count < total else MINT, bold=True, right=True)

        self._panel(width - 215, 18, 193, 60)
        self._label(self._clock(seconds), width - 198, 30, 20, bold=True)
        self._button("pause", "Pause", width - 112, 28, 80, h=40)
        if course.boosts:
            self._panel(width - 215, 88, 193, 41, MINT if boost_active else EDGE)
            text = "Tailwind active" if boost_active else f"Wind rings   {boosts} / {len(course.boosts)}"
            self._label(text, width - 201, 98, 14, MINT, bold=True)

        if status or not tracked or mode == "practice":
            y = height - 91
            self._panel(22, y, 505, 69)
            caption = ("Tracking paused" if not tracked else
                       "Practice · simulated camera" if mode == "practice" else "Flight guidance")
            self._label(caption, 38, y + 8, 14, GOLD, bold=True)
            self._wrap(status or "Click to steer · WASD · Esc pauses", 38, y + 31, 470, size=14)
        else:
            y = height - 56
            self._panel(22, y, 273, 34)
            self._label("Click to steer  ·  WASD  ·  Esc", 36, y + 6, 14, MUTED)

    def _dialog(self, width, height, course, phase, count, seconds, best, record, mode):
        self._shade()
        x, y = (width - 460) / 2, (height - 294) / 2
        self._panel(x, y, 460, 294, GOLD, fill=(17, 36, 38))
        self._label(course.name + ("  ·  Practice" if mode == "practice" else ""), x+26, y+21, 15, GOLD, bold=True)
        paused = phase == "paused"
        self._label("Flight paused" if paused else "Flock reunited", x+24, y+49, 39, serif=True, bold=True)
        if paused:
            self._label(f"{count} of {len(course.perches)} chicks gathered   ·   {self._clock(seconds)} elapsed",
                        x+27, y+118, 16, MUTED)
            self._button("resume", "Resume", x+26, y+215, 110, primary=True)
            self._button("restart", "Restart", x+149, y+215, 105)
        else:
            time = ceil(seconds*100)/100
            self._label(f"Flight time   {time:.2f}s", x+27, y+116, 21, bold=True)
            self._label("New personal best" if record else f"Personal best   {best:.2f}s",
                        x+27, y+153, 15, MINT)
            self._label(f"Target met · {course.par}s" if seconds <= course.par else f"Target time   {course.par}s",
                        x+27, y+178, 15, GOLD)
            self._button("restart", "Fly again", x+26, y+222, 153, primary=True)
        self._button("menu", "Choose course", x+286, y+215 if paused else y+222, 148)

    def draw(self, surface, *, phase, tracked, count, seconds, status, camera_ready,
             course, records, mode, boosts=0, boost_active=False, record=False):
        self.surface = surface
        self.scale = min(surface.get_width()/1100, surface.get_height()/620, 1.7)
        self.buttons = {}
        width, height = surface.get_width()/self.scale, surface.get_height()/self.scale
        if phase == "briefing":
            self._menu(width, height, course, records)
        elif phase == "scanning":
            self._scan(width, height, course, status, camera_ready)
        elif phase == "flying":
            self._flight(width, height, course, tracked, count, seconds, status, boosts, boost_active, mode)
        else:
            self._dialog(width, height, course, phase, count, seconds, records.get((mode, course.key), seconds), record, mode)
        return self.buttons
