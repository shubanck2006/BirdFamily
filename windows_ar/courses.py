"""Course layouts in metres relative to the printed marker."""

from dataclasses import dataclass
from math import cos, sin, tau


@dataclass(frozen=True)
class Course:
    key: str
    name: str
    feature: str
    par: int
    home: tuple
    perches: tuple
    boosts: tuple = ()
    roam: float = 0.0

    def chick_position(self, index, seconds):
        x, y = self.perches[index]
        if self.roam:
            phase = seconds * 1.85 + index * tau / len(self.perches)
            x += self.roam * cos(phase)
            y += self.roam * sin(phase) * .68
        return x, y


COURSES = (
    Course("cedar", "Cedar Hollow", "A quiet first flight", 19, (-.22, -.17),
           ((-.23, .06), (-.12, .23), (.13, .22), (.24, .07), (.20, -.17))),
    Course("river", "Riverbend", "Catch the tailwind", 21, (.20, -.17),
           ((-.025, -.21), (-.23, -.14), (-.24, .055), (-.15, .22), (.095, .235), (.24, .115)),
           ((-.215, -.045), (.145, .225), (.25, -.061))),
    Course("ridge", "Sunset Ridge", "Chase roaming chicks", 25, (0, -.21),
           ((-.24, -.16), (-.26, .025), (-.181, .175), (-.032, .235),
            (.157, .208), (.25, .065), (.22, -.135)), roam=.031),
)
