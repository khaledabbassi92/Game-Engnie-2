"""Fade-out -> (swap callback) -> fade-in transitions. Input is blocked while active."""
import pygame
from engine import gfx


class TransitionManager:
    def __init__(self, size):
        self.overlay = pygame.Surface(size)
        self.overlay.fill((0, 0, 0))
        self.state = "idle"  # idle | out | hold | in
        self.t = 0.0
        self.d_out = self.d_in = 0.5
        self.hold = 0.05
        self.callback = None
        self.alpha = 0.0

    @property
    def blocking(self):
        return self.state != "idle"

    def fade_in_from_black(self, duration=2.2):
        self.state, self.t, self.d_in, self.alpha = "in", 0.0, duration, 1.0

    def start(self, callback, out=0.5, inn=0.7, hold=0.06):
        if self.state != "idle":
            return False
        self.callback, self.d_out, self.d_in, self.hold = callback, out, inn, hold
        self.state, self.t = "out", 0.0
        return True

    def update(self, dt):
        if self.state == "idle":
            return
        self.t += dt
        if self.state == "out":
            self.alpha = gfx.smoothstep(self.t / self.d_out)
            if self.t >= self.d_out:
                self.alpha, self.state, self.t = 1.0, "hold", 0.0
                if self.callback:
                    cb, self.callback = self.callback, None
                    cb()
        elif self.state == "hold":
            if self.t >= self.hold:
                self.state, self.t = "in", 0.0
        elif self.state == "in":
            self.alpha = 1.0 - gfx.smoothstep(self.t / self.d_in)
            if self.t >= self.d_in:
                self.alpha, self.state = 0.0, "idle"

    def draw(self, surface):
        if self.alpha > 0.003:
            self.overlay.set_alpha(int(255 * self.alpha))
            surface.blit(self.overlay, (0, 0))
