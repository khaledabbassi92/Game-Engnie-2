"""Reusable image-based visual-novel scene. Content and branching live outside this module."""
import math
import random

import pygame

from engine.config import ASSETS_DIR, INTERNAL_W as W, INTERNAL_H as H
from engine.scene_manager import Scene
from engine.story_runtime import Story, StoryError


class StoryScene(Scene):
    uses_backdrop = False

    def __init__(self, game, story_file=None, loaded=False):
        super().__init__(game)
        self.story = Story(story_file or (ASSETS_DIR.parent / "data" / "the_demon.json"))
        self.state = self.story.new_state()
        self.font = game.fonts.get("ui", 24)
        self.name_font = game.fonts.get("ui", 19, bold=True)
        self.small = game.fonts.get("mono", 14)
        self.title_font = game.fonts.get("title", 38, bold=True)
        self.time = 0.0
        self.selected = 0
        self.reveal = 0.0
        self.transition_t = 1.0
        self.backgrounds = {}
        self._ambience = None
        self.presence_timer = 14.0
        self.apparition = 0.0
        if loaded:
            payload = game.saves.load()
            if payload and payload.get("story") == self.story.data.get("id"):
                candidate = payload.get("state", {})
                if candidate.get("scene") in self.story.data["scenes"]:
                    self.state = candidate
        if not self.state.get("visits"):
            self.story.enter(self.state)

    def on_enter(self):
        self._sync_audio()

    def _sync_audio(self):
        scene = self.story.current(self.state)
        ambience = tuple(scene.get("ambience", [])[:2])
        if ambience != self._ambience:
            self.game.audio.fade_out_all(600)
            for sound in ambience:
                self.game.audio.play_loop(sound, 0.45, fade_ms=800)
            self._ambience = ambience
        for sound in scene.get("audio", []):
            self.game.audio.play(sound, 0.85)

    def _menu(self):
        from ui.main_menu import MainMenu
        self.game.audio.fade_out_all(700)
        self.game.scenes.change(lambda: MainMenu(self.game), out=0.7, inn=1.0)

    def _save(self):
        self.game.saves.save(self.state, self.story.data.get("id", "story"))
        self.game.audio.play("click", 0.5)

    def _choose(self, index):
        if self.story.current(self.state).get("ending"):
            self._menu()
            return
        try:
            scene = self.story.choose(self.state, index)
        except StoryError:
            self.game.audio.play("deny")
            return
        self.selected, self.time, self.reveal, self.transition_t = 0, 0.0, 0.0, 0.0
        self._ambience = None
        self._sync_audio()
        if scene.get("jumpscare"):
            self.game.postfx.trigger_glitch(0.7, 1.4)
            self.game.audio.play("sting")
        self._save()

    def _choice_rects(self, choices):
        count = len(choices)
        if not count:
            return []
        height = 46
        top = 505 + max(0, (200 - count * 50) // 2)
        return [pygame.Rect(235, top + i * 50, 810, height) for i in range(count)]

    def handle_event(self, event):
        choices = self.story.available_choices(self.state)
        ending = bool(self.story.current(self.state).get("ending"))
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._menu()
            elif event.key == pygame.K_F5:
                self._save()
            elif event.key in (pygame.K_UP, pygame.K_w) and choices:
                self.selected = (self.selected - 1) % len(choices)
            elif event.key in (pygame.K_DOWN, pygame.K_s) and choices:
                self.selected = (self.selected + 1) % len(choices)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.reveal >= 1:
                self._choose(0 if ending else self.selected)
        elif event.type == pygame.MOUSEMOTION:
            pos = self.game.to_internal(event.pos)
            for i, rect in enumerate(self._choice_rects(choices)):
                if rect.collidepoint(pos):
                    self.selected = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.game.to_internal(event.pos)
            if pygame.Rect(1090, 16, 155, 42).collidepoint(pos):
                self._save()
            elif ending:
                self._menu()
            elif self.reveal >= 1:
                for i, rect in enumerate(self._choice_rects(choices)):
                    if rect.collidepoint(pos):
                        self._choose(i)
                        break

    def update(self, dt):
        self.time += dt
        self.reveal = min(1.0, self.reveal + dt * 1.8)
        self.transition_t = min(0.8, self.transition_t + dt)
        if self.story.current(self.state).get("threat_tick"):
            value = self.state["variables"].get("demon", 1)
            self.state["variables"]["demon"] = min(5, value + dt * 0.02)
        self.presence_timer -= dt
        self.apparition = max(0.0, self.apparition - dt)
        if self.presence_timer <= 0 and self.story.demon_level(self.state) >= 2:
            if self.apparition > 0:
            ghost = pygame.Surface((W, H), pygame.SRCALPHA)
            alpha = int(115 * min(1.0, self.apparition * 1.5))
            x = W - 250 if int(self.time * 2) % 2 else 170
            pygame.draw.ellipse(ghost, (0, 0, 0, alpha), (x, 105, 92, 170))
            pygame.draw.polygon(ghost, (0, 0, 0, alpha), [(x + 8, 250), (x + 85, 250), (x + 120, 590), (x - 30, 590)])
            pygame.draw.circle(ghost, (115, 10, 10, alpha), (x + 30, 170), 4)
            pygame.draw.circle(ghost, (115, 10, 10, alpha), (x + 61, 170), 4)
            surface.blit(ghost, (0, 0))
        threat = self.story.demon_level(self.state)
            self.presence_timer = random.uniform(17.0, 34.0) / max(1.0, threat * 0.45)
            self.apparition = random.uniform(0.45, 1.1) if threat >= 3 else 0.0
            self.game.audio.play(random.choice(["footsteps", "whisper", "creak"]), 0.55)
            if threat >= 4 and random.random() < 0.28:
                self.game.postfx.trigger_glitch(0.22, 0.8)

    def _fallback(self, key):
        seed = sum(map(ord, key))
        rng = random.Random(seed)
        image = pygame.Surface((W, H))
        base = (7 + seed % 9, 7 + seed % 7, 9 + seed % 8)
        image.fill(base)
        for _ in range(24):
            x, y = rng.randrange(W), rng.randrange(H)
            r = rng.randrange(25, 150)
            shade = (base[0] + rng.randrange(3, 16), base[1] + rng.randrange(2, 10), base[2] + rng.randrange(2, 9))
            pygame.draw.circle(image, shade, (x, y), r)
        vanish = (W // 2 + rng.randrange(-90, 90), 210 + rng.randrange(-35, 65))
        pygame.draw.polygon(image, (2, 2, 3), [(0, 0), (W, 0), (vanish[0] + 145, vanish[1]), (vanish[0] - 145, vanish[1])])
        pygame.draw.polygon(image, (18, 15, 14), [(0, H), (W, H), (vanish[0] + 145, vanish[1]), (vanish[0] - 145, vanish[1])])
        pygame.draw.line(image, (62, 22, 20), (0, H), vanish, 3)
        pygame.draw.line(image, (62, 22, 20), (W, H), vanish, 3)
        return image

    def _background(self, scene):
        key = scene.get("background", "void")
        if key not in self.backgrounds:
            path = ASSETS_DIR / "stories" / self.story.data.get("id", "story") / key
            try:
                self.backgrounds[key] = pygame.transform.smoothscale(pygame.image.load(str(path)).convert(), (W, H))
            except (pygame.error, OSError):
                self.backgrounds[key] = self._fallback(key)
        return self.backgrounds[key]

    def draw(self, surface):
        scene = self.story.current(self.state)
        surface.blit(self._background(scene), (0, 0))
        character = scene.get("character")
        if character:
            path = ASSETS_DIR / "stories" / self.story.data.get("id", "story") / character
            try:
                portrait = pygame.image.load(str(path)).convert_alpha()
                portrait = pygame.transform.smoothscale(portrait, (400, 570))
                surface.blit(portrait, (W - 420, 70))
            except (pygame.error, OSError):
                pass

        threat = self.story.demon_level(self.state)
        if threat:
            alpha = min(48, int(threat * (5 + 4 * (math.sin(self.time * (1 + threat * .35)) + 1))))
            tint = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.rect(tint, (80, 0, 0, alpha), (0, 0, W, H), 28)
            surface.blit(tint, (0, 0))

        header = pygame.Surface((W, 62), pygame.SRCALPHA)
        header.fill((3, 3, 4, 220))
        surface.blit(header, (0, 0))
        title = self.small.render(self.story.data.get("title", "STORY").upper(), True, (170, 153, 137))
        surface.blit(title, (42, 22))
        status = f"THREAT {threat}/5  |  FEAR {int(self.state['variables'].get('fear', 0))}  |  ITEMS {len(self.state['inventory'])}"
        status_surf = self.small.render(status, True, (155, 125, 115))
        surface.blit(status_surf, (W - status_surf.get_width() - 205, 22))
        surface.blit(self.small.render("F5  SAVE", True, (185, 170, 155)), (1145, 22))

        panel = pygame.Surface((W - 100, 218), pygame.SRCALPHA)
        panel.fill((3, 3, 4, 226))
        surface.blit(panel, (50, 270))
        speaker = scene.get("speaker", "")
        if speaker:
            name = self.name_font.render(speaker.upper(), True, (184, 48, 43))
            surface.blit(name, (88, 291))
        text = scene.get("text", "")
        text = text[:int(len(text) * self.reveal)]
        lines, line = [], ""
        for word in text.split():
            candidate = (line + " " + word).strip()
            if self.font.size(candidate)[0] > 1080 and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        y = 332 if speaker else 310
        for line in lines[:4]:
            surface.blit(self.font.render(line, True, (224, 215, 201)), (88, y))
            y += 37

        choices = self.story.available_choices(self.state)
        ending = scene.get("ending")
        if ending:
            label = self.title_font.render(ending.get("title", "ENDING"), True, (190, 42, 38))
            surface.blit(label, (W // 2 - label.get_width() // 2, 535))
            prompt = self.small.render("CLICK OR PRESS ENTER TO RETURN TO THE MAIN MENU", True, (190, 180, 168))
            surface.blit(prompt, (W // 2 - prompt.get_width() // 2, 640))
        else:
            for i, (choice, rect) in enumerate(zip(choices, self._choice_rects(choices))):
                active = i == self.selected
                box = pygame.Surface(rect.size, pygame.SRCALPHA)
                box.fill((72, 14, 14, 225) if active else (4, 4, 5, 220))
                surface.blit(box, rect.topleft)
                pygame.draw.rect(surface, (145, 38, 34) if active else (58, 50, 44), rect, 1)
                label = self.font.render(choice["text"], True, (238, 226, 211) if active else (165, 154, 143))
                surface.blit(label, (rect.x + 20, rect.y + (rect.height - label.get_height()) // 2))
        if self.state["inventory"]:
            inventory = "CARRYING: " + "  /  ".join(self.state["inventory"])
            surface.blit(self.small.render(inventory[:130], True, (165, 145, 125)), (52, H - 25))
        if self.transition_t < 0.8:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, int(145 * math.sin(math.pi * self.transition_t / 0.8))))
            surface.blit(veil, (0, 0))
