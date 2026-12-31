#!/usr/bin/env python3
"""GALAXY WARE: NOVA FRONTIER — Enhanced, asset-free arcade space shooter.

Controls
--------
Move: WASD / arrow keys
Aim: mouse (optional)
Fire: Space / left mouse button (hold)
Dash: Left Shift
Pause: P / Escape
Use menus: mouse or arrow keys + Enter
"""
import json
import math
import random
import sys
from pathlib import Path

import pygame

TITLE = "GALAXY WARE: NOVA FRONTIER"
WIDTH, HEIGHT = 1280, 720
FPS = 60
SAVE_PATH = Path.home() / ".local" / "share" / "galaxy-ware" / "savegame.json"

BLACK = (5, 7, 18)
WHITE = (239, 246, 255)
CYAN = (63, 231, 255)
BLUE = (73, 130, 255)
PURPLE = (180, 95, 255)
PINK = (255, 75, 157)
RED = (255, 75, 86)
ORANGE = (255, 157, 70)
GOLD = (255, 216, 95)
GREEN = (76, 245, 164)
MUTED = (135, 157, 190)
PANEL = (15, 23, 43)
PANEL2 = (22, 34, 61)

pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(TITLE)
clock = pygame.time.Clock()
FONT_TINY = pygame.font.Font(None, 20)
FONT_SMALL = pygame.font.Font(None, 25)
FONT = pygame.font.Font(None, 32)
FONT_MED = pygame.font.Font(None, 43)
FONT_BIG = pygame.font.Font(None, 68)
FONT_HUGE = pygame.font.Font(None, 92)


def clamp(value, low, high):
    return max(low, min(high, value))


def draw_text(text, pos, font=FONT, color=WHITE, anchor="topleft"):
    surf = font.render(str(text), True, color)
    rect = getattr(surf, "get_rect")(**{anchor: pos})
    screen.blit(surf, rect)
    return rect


def rounded_rect(rect, color, radius=12, width=0, surface=None):
    pygame.draw.rect(surface or screen, color, rect, width, border_radius=radius)


def panel(rect, active=False):
    rounded_rect(rect, PANEL2, 16)
    rounded_rect(rect, CYAN if active else (45, 63, 96), 16, 2)


def glow(pos, radius, color, alpha=35):
    radius = max(3, int(radius))
    layer = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    for r in range(radius, 2, -max(2, radius // 7)):
        a = int(alpha * (r / radius) ** 2)
        pygame.draw.circle(layer, (*color, a), (radius + 2, radius + 2), r)
    screen.blit(layer, (int(pos[0] - radius - 2), int(pos[1] - radius - 2)))


def fresh_save():
    return {
        "credits": 350, "best_score": 0, "best_sector": 1, "runs": 0,
        "ship": 0, "weapon": 0, "owned_weapons": [0],
        "upgrades": {"hull": 0, "damage": 0, "fire": 0, "speed": 0}
    }


def load_save():
    data = fresh_save()
    try:
        raw = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return data
        for key in ("credits", "best_score", "best_sector", "runs", "ship", "weapon"):
            try:
                data[key] = int(raw.get(key, data[key]))
            except (ValueError, TypeError, OverflowError):
                pass
        data["credits"] = max(0, data["credits"])
        data["best_score"] = max(0, data["best_score"])
        data["best_sector"] = max(1, data["best_sector"])
        data["runs"] = max(0, data["runs"])
        data["ship"] = int(clamp(data["ship"], 0, 4))
        data["weapon"] = int(clamp(data["weapon"], 0, 4))
        owned = raw.get("owned_weapons", [0])
        if not isinstance(owned, list):
            owned = [0]
        data["owned_weapons"] = sorted({0, *[int(x) for x in owned
            if isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 4]})
        if data["weapon"] not in data["owned_weapons"]:
            data["weapon"] = 0
        upgrades = raw.get("upgrades", {})
        if isinstance(upgrades, dict):
            for key in data["upgrades"]:
                try:
                    data["upgrades"][key] = int(clamp(int(upgrades.get(key, 0)), 0, 12))
                except (ValueError, TypeError, OverflowError):
                    pass
    except (OSError, ValueError, TypeError):
        pass
    return data


save_data = load_save()


def save_game():
    try:
        SAVE_PATH.parent.mkdir(parents=True, exist_ok=True)
        temp = SAVE_PATH.with_suffix(".tmp")
        temp.write_text(json.dumps(save_data, indent=2), encoding="utf-8")
        temp.replace(SAVE_PATH)
    except OSError as exc:
        print(f"Save warning: {exc}", file=sys.stderr)


SHIPS = [
    {"name": "NOVA SCOUT", "cost": 0, "hp": 100, "speed": 340, "damage": 1.0, "color": CYAN, "desc": "Balanced interceptor"},
    {"name": "SOLAR FANG", "cost": 500, "hp": 115, "speed": 375, "damage": 1.05, "color": ORANGE, "desc": "Fast attack craft"},
    {"name": "EMERALD WARD", "cost": 900, "hp": 150, "speed": 310, "damage": 1.15, "color": GREEN, "desc": "Armored guardian"},
    {"name": "VOID REAPER", "cost": 1500, "hp": 125, "speed": 350, "damage": 1.45, "color": PURPLE, "desc": "High-output destroyer"},
    {"name": "DREADNOUGHT", "cost": 2600, "hp": 205, "speed": 270, "damage": 1.65, "color": RED, "desc": "Heavy siege vessel"},
]
WEAPONS = [
    {"name": "PULSE", "cost": 0, "damage": 1.0, "shots": 1, "spread": 0.0, "rate": 0.24, "color": CYAN, "desc": "Reliable energy bolts"},
    {"name": "TRIDENT", "cost": 450, "damage": 0.7, "shots": 3, "spread": 0.18, "rate": 0.34, "color": BLUE, "desc": "Three-lane spread"},
    {"name": "PLASMA", "cost": 850, "damage": 1.7, "shots": 1, "spread": 0.0, "rate": 0.42, "color": PURPLE, "desc": "Heavy plasma charge"},
    {"name": "RAILSTORM", "cost": 1450, "damage": 1.3, "shots": 2, "spread": 0.08, "rate": 0.30, "color": GOLD, "desc": "Twin piercing rails"},
    {"name": "NOVA LANCE", "cost": 2300, "damage": 1.15, "shots": 5, "spread": 0.24, "rate": 0.43, "color": PINK, "desc": "Wide cosmic barrage"},
]
UPGRADES = [
    ("hull", "HULL REINFORCEMENT", 120, "More maximum integrity"),
    ("damage", "AMPLIFIER CORE", 150, "Increase all weapon damage"),
    ("fire", "RAPID CYCLE", 180, "Reduce weapon cooldown"),
    ("speed", "VECTOR THRUSTERS", 130, "Increase movement speed"),
]


class Star:
    def __init__(self):
        self.reset(random_y=True)

    def reset(self, random_y=False):
        self.x = random.randrange(WIDTH)
        self.y = random.randrange(HEIGHT) if random_y else -4
        self.depth = random.choice((1, 1, 1, 2, 2, 3))
        self.speed = (22 + self.depth * 32) * random.uniform(.7, 1.3)
        self.phase = random.random() * math.tau

    def update(self, dt, speed=1.0):
        self.y += self.speed * speed * dt
        self.phase += dt * 2
        if self.y > HEIGHT + 4:
            self.reset()

    def draw(self):
        bright = int(95 + 120 * (self.depth / 3) * (.75 + .25 * math.sin(self.phase)))
        color = (bright // 2, min(255, bright), min(255, bright + 30))
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.depth)


class Particle:
    def __init__(self, x, y, color, count_speed=180, life=.55, size=3):
        self.x, self.y = float(x), float(y)
        angle = random.random() * math.tau
        speed = random.uniform(count_speed * .15, count_speed)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.color = color
        self.life = self.max_life = life * random.uniform(.6, 1.3)
        self.size = size

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= max(0, 1 - 1.7 * dt)
        self.vy *= max(0, 1 - 1.7 * dt)
        self.life -= dt

    def draw(self):
        if self.life > 0:
            r = max(1, int(self.size * self.life / self.max_life))
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), r)


stars = [Star() for _ in range(190)]
particles = []


def burst(x, y, color, count=18, speed=190):
    for _ in range(count):
        particles.append(Particle(x, y, color, speed, random.uniform(.3, .8), random.randint(2, 5)))
    if len(particles) > 850:
        del particles[:len(particles) - 850]


class Projectile:
    def __init__(self, x, y, vx, vy, damage, friendly=True, color=CYAN, radius=4, homing=False):
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = float(vx), float(vy)
        self.damage, self.friendly, self.color = damage, friendly, color
        self.radius, self.life, self.homing = radius, 3.0, homing

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def draw(self):
        glow((self.x, self.y), self.radius * 3, self.color, 26)
        tail = (int(self.x - self.vx * .035), int(self.y - self.vy * .035))
        pygame.draw.line(screen, self.color, tail, (int(self.x), int(self.y)), max(2, self.radius))
        pygame.draw.circle(screen, WHITE if self.friendly else self.color,
                           (int(self.x), int(self.y)), max(1, self.radius - 1))


class Enemy:
    def __init__(self, x, y, sector, kind=0):
        self.x, self.y = float(x), float(y)
        self.sector, self.kind = sector, kind
        self.r = 15 if kind == 0 else (23 if kind == 1 else 19)
        self.hp = (28 + sector * 7) * (1.0 if kind == 0 else (1.9 if kind == 1 else 1.35))
        self.max_hp = self.hp
        self.speed = (80 + sector * 3.5) * (1.15 if kind == 2 else 1)
        self.phase = random.random() * math.tau
        self.fire_timer = random.uniform(.8, 1.8)
        self.color = (ORANGE, RED, PURPLE)[kind]

    def update(self, dt, enemy_shots):
        self.phase += dt * (1.8 + self.kind * .3)
        self.y += self.speed * dt
        self.x += math.sin(self.phase) * (38 + self.kind * 18) * dt
        self.x = clamp(self.x, 25, WIDTH - 25)
        self.fire_timer -= dt
        if self.fire_timer <= 0 and self.y > 10:
            self.fire_timer = max(.5, random.uniform(1.0, 2.0) - self.sector * .012)
            dx, dy = player.x - self.x, player.y - self.y
            length = max(1, math.hypot(dx, dy))
            velocity = 190 + self.sector * 2
            enemy_shots.append(Projectile(self.x, self.y, dx / length * velocity,
                dy / length * velocity, 9 + self.sector * .7, False, self.color, 5))

    def draw(self):
        glow((self.x, self.y), self.r * 2, self.color, 23)
        pts = [(self.x, self.y - self.r), (self.x - self.r, self.y + self.r * .7),
               (self.x, self.y + self.r * .25), (self.x + self.r, self.y + self.r * .7)]
        pygame.draw.polygon(screen, self.color, [(int(x), int(y)) for x, y in pts])
        pygame.draw.circle(screen, (255, 225, 180), (int(self.x), int(self.y)), 4)
        if self.hp < self.max_hp:
            pygame.draw.rect(screen, (40, 20, 36), (self.x - self.r, self.y - self.r - 9, self.r * 2, 4))
            pygame.draw.rect(screen, GREEN, (self.x - self.r, self.y - self.r - 9,
                self.r * 2 * max(0, self.hp / self.max_hp), 4))


class Boss:
    def __init__(self, sector):
        self.sector = sector
        self.x, self.y = WIDTH / 2, 130
        self.phase = 0.0
        self.r = 64
        self.max_hp = 950 + sector * 190
        self.hp = self.max_hp
        self.fire_timer = .65
        self.volley = 0

    def update(self, dt, enemy_shots):
        self.phase += dt
        self.x = WIDTH / 2 + math.sin(self.phase * .75) * 330
        self.y = 125 + math.sin(self.phase * 1.6) * 25
        self.fire_timer -= dt
        if self.fire_timer <= 0:
            self.fire_timer = max(.32, .82 - self.sector * .006)
            self.volley += 1
            speed = 185 + self.sector * 2
            if self.volley % 3 == 0:
                for offset in (-.38, -.19, 0, .19, .38):
                    a = math.pi / 2 + offset
                    enemy_shots.append(Projectile(self.x, self.y + 30, math.cos(a) * speed,
                        math.sin(a) * speed, 12 + self.sector * .6, False, PINK, 7))
            else:
                dx, dy = player.x - self.x, player.y - self.y
                length = max(1, math.hypot(dx, dy))
                enemy_shots.append(Projectile(self.x, self.y + 24, dx / length * speed,
                    dy / length * speed, 15 + self.sector * .5, False, RED, 7))

    def draw(self):
        glow((self.x, self.y), 105, PURPLE, 35)
        pulse = 5 * math.sin(self.phase * 4)
        pts = [(self.x, self.y - 62 - pulse), (self.x - 55, self.y - 20),
               (self.x - 72, self.y + 25), (self.x - 30, self.y + 47),
               (self.x, self.y + 28), (self.x + 30, self.y + 47),
               (self.x + 72, self.y + 25), (self.x + 55, self.y - 20)]
        pygame.draw.polygon(screen, (95, 45, 145), [(int(x), int(y)) for x, y in pts])
        pygame.draw.polygon(screen, PURPLE, [(int(x), int(y)) for x, y in pts], 3)
        pygame.draw.circle(screen, PINK, (int(self.x), int(self.y)), 15)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 5)
        rect = pygame.Rect(WIDTH // 2 - 250, 84, 500, 13)
        rounded_rect(rect, (50, 25, 55), 6)
        rounded_rect((rect.x, rect.y, int(rect.w * max(0, self.hp / self.max_hp)), rect.h), PINK, 6)
        draw_text("WARDEN CLASS / BOSS", (WIDTH // 2, 65), FONT_SMALL, PINK, "center")


class Player:
    def __init__(self):
        self.x, self.y = WIDTH / 2, HEIGHT - 100
        self.ship_id = save_data["ship"]
        self.weapon_id = save_data["weapon"]
        self.cooldown = 0
        self.dash_cd = 0
        self.invulnerable = 0
        self.shield_time = 0
        self.hp = 100
        self.max_hp = 100
        self.radius = 18
        self.reset(keep_health=False)

    def reset(self, keep_health=False):
        ship = SHIPS[save_data["ship"]]
        old_ratio = self.hp / max(1, self.max_hp) if hasattr(self, "max_hp") else 1
        upgrades = save_data["upgrades"]
        self.max_hp = ship["hp"] + upgrades["hull"] * 12
        self.speed = ship["speed"] + upgrades["speed"] * 12
        self.damage_mult = ship["damage"] * (1 + upgrades["damage"] * .12)
        self.fire_mult = max(.55, 1 - upgrades["fire"] * .055)
        self.hp = min(self.max_hp, self.max_hp * old_ratio) if keep_health else self.max_hp
        self.x, self.y = WIDTH / 2, HEIGHT - 100
        self.cooldown = 0
        self.dash_cd = 0
        self.invulnerable = 1.0
        self.shield_time = 0

    def shoot(self, shots):
        weapon = WEAPONS[save_data["weapon"]]
        base_speed = 660
        for i in range(weapon["shots"]):
            offset = (i - (weapon["shots"] - 1) / 2) * weapon["spread"]
            vx = math.sin(offset) * base_speed
            vy = -math.cos(offset) * base_speed
            shots.append(Projectile(self.x, self.y - 22, vx, vy,
                13 * self.damage_mult * weapon["damage"], True, weapon["color"],
                4 if weapon["damage"] < 1.5 else 6))
        self.cooldown = weapon["rate"] * self.fire_mult

    def update(self, dt, shots, keys, mouse_pos, firing, dash_pressed, mouse_steer=False):
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        length = math.hypot(dx, dy)
        if length:
            dx, dy = dx / length, dy / length
        if dash_pressed and self.dash_cd <= 0 and length:
            self.x += dx * 145
            self.y += dy * 145
            self.dash_cd = 2.5
            self.invulnerable = max(self.invulnerable, .42)
            burst(self.x, self.y, CYAN, 20, 260)
        self.x = clamp(self.x + dx * self.speed * dt, 28, WIDTH - 28)
        self.y = clamp(self.y + dy * self.speed * dt, 95, HEIGHT - 28)
        self.cooldown = max(0, self.cooldown - dt)
        self.dash_cd = max(0, self.dash_cd - dt)
        self.invulnerable = max(0, self.invulnerable - dt)
        self.shield_time = max(0, self.shield_time - dt)
        if firing and self.cooldown <= 0:
            self.shoot(shots)
        # Mouse position subtly steers the craft when left-click is used.
        if mouse_steer and pygame.mouse.get_focused():
            mx, my = mouse_pos
            self.x += (mx - self.x) * min(1, dt * 2.8)
            self.y += (my - self.y) * min(1, dt * 2.8)
            self.x = clamp(self.x, 28, WIDTH - 28)
            self.y = clamp(self.y, 95, HEIGHT - 28)

    def draw(self):
        color = SHIPS[save_data["ship"]]["color"]
        if self.invulnerable > 0 and int(self.invulnerable * 18) % 2:
            return
        glow((self.x, self.y), 36, color, 38)
        pts = [(self.x, self.y - 26), (self.x - 22, self.y + 21),
               (self.x, self.y + 12), (self.x + 22, self.y + 21)]
        pygame.draw.polygon(screen, color, [(int(x), int(y)) for x, y in pts])
        pygame.draw.polygon(screen, WHITE, [(int(self.x), int(self.y - 16)),
            (int(self.x - 7), int(self.y + 8)), (int(self.x), int(self.y + 4)),
            (int(self.x + 7), int(self.y + 8))])
        flame = random.randint(10, 23)
        pygame.draw.polygon(screen, ORANGE, [(int(self.x - 7), int(self.y + 18)),
            (int(self.x), int(self.y + 18 + flame)), (int(self.x + 7), int(self.y + 18))])
        if self.shield_time > 0:
            pygame.draw.circle(screen, CYAN, (int(self.x), int(self.y)), 31, 2)
        if self.dash_cd > 0:
            pygame.draw.arc(screen, BLUE, (self.x - 27, self.y - 27, 54, 54),
                -math.pi / 2, -math.pi / 2 + math.tau * (1 - self.dash_cd / 2.5), 3)


class PowerUp:
    TYPES = {"repair": GREEN, "shield": CYAN, "overdrive": GOLD, "credits": GOLD}

    def __init__(self, x, y, kind):
        self.x, self.y, self.kind = x, y, kind
        self.phase = random.random() * math.tau
        self.r = 13

    def update(self, dt):
        self.y += 105 * dt
        self.phase += dt * 3

    def draw(self):
        color = self.TYPES[self.kind]
        glow((self.x, self.y), 24, color, 26)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.r, 2)
        symbol = {"repair": "+", "shield": "S", "overdrive": "»", "credits": "$"}[self.kind]
        draw_text(symbol, (self.x, self.y - 1), FONT_SMALL, color, "center")


player = Player()
friendly_shots = []
enemy_shots = []
enemies = []
powerups = []
boss = None
sector = 1
score = 0
combo = 0
combo_timer = 0
elapsed = 0
spawn_timer = 0
sector_kills = 0
sector_goal = 12
screen_shake = 0
flash_alpha = 0
overdrive_timer = 0
game_state = "menu"
menu_index = 0
hangar_index = save_data["ship"]
weapon_index = save_data["weapon"]
notice = ""
notice_timer = 0
sound_enabled = True
particles = particles


def toast(message, duration=1.8):
    global notice, notice_timer
    notice, notice_timer = message, duration


def start_run():
    global game_state, sector, score, combo, combo_timer, elapsed, spawn_timer
    global sector_kills, sector_goal, screen_shake, flash_alpha, overdrive_timer
    global friendly_shots, enemy_shots, enemies, powerups, boss
    sector, score, combo, combo_timer, elapsed = 1, 0, 0, 0, 0
    spawn_timer, sector_kills, sector_goal = .5, 0, 12
    screen_shake, flash_alpha, overdrive_timer = 0, 0, 0
    friendly_shots, enemy_shots, enemies, powerups = [], [], [], []
    boss = None
    player.reset(keep_health=False)
    save_data["runs"] += 1
    game_state = "game"
    toast("SECTOR 01 // ENGAGE")


def award_enemy(enemy):
    global score, combo, combo_timer, sector_kills, screen_shake
    score += (100 if enemy.kind == 0 else 180 if enemy.kind == 1 else 145) * max(1, combo // 4 + 1)
    save_data["credits"] += 12 + sector * 2
    combo += 1
    combo_timer = 2.2
    sector_kills += 1
    burst(enemy.x, enemy.y, enemy.color, 15 if enemy.kind == 0 else 25, 210)
    if random.random() < .13:
        kind = random.choices(["repair", "shield", "overdrive", "credits"], [30, 25, 25, 20])[0]
        powerups.append(PowerUp(enemy.x, enemy.y, kind))
    if enemy.kind == 1:
        screen_shake = max(screen_shake, 5)


def damage_player(amount):
    global game_state, screen_shake, flash_alpha
    if player.invulnerable > 0 or player.shield_time > 0:
        return
    player.hp -= amount
    player.invulnerable = .72
    screen_shake = max(screen_shake, 9)
    flash_alpha = 90
    burst(player.x, player.y, RED, 24, 240)
    if player.hp <= 0:
        player.hp = 0
        save_data["best_score"] = max(save_data["best_score"], score)
        save_data["best_sector"] = max(save_data["best_sector"], sector)
        save_game()
        game_state = "gameover"


def next_sector():
    global sector, sector_kills, sector_goal, spawn_timer, boss, enemies, enemy_shots
    global player, game_state
    if sector >= 30:
        save_data["best_score"] = max(save_data["best_score"], score)
        save_data["best_sector"] = max(save_data["best_sector"], sector)
        save_game()
        game_state = "victory"
        return
    sector += 1
    sector_kills = 0
    sector_goal = 10 + sector * 2
    spawn_timer = 1.1
    boss = None
    enemies.clear()
    enemy_shots.clear()
    player.hp = min(player.max_hp, player.hp + player.max_hp * .12)
    save_data["credits"] += 100 + sector * 8
    toast(f"SECTOR {sector:02d} // CLEARANCE GRANTED")


def update_game(dt):
    global elapsed, spawn_timer, boss, screen_shake, flash_alpha, combo, combo_timer, overdrive_timer
    elapsed += dt
    screen_shake = max(0, screen_shake - 22 * dt)
    flash_alpha = max(0, flash_alpha - 180 * dt)
    combo_timer -= dt
    if combo_timer <= 0:
        combo = 0
    overdrive_timer = max(0, overdrive_timer - dt)

    keys = pygame.key.get_pressed()
    mouse_buttons = pygame.mouse.get_pressed(3)
    firing = keys[pygame.K_SPACE] or mouse_buttons[0]
    dash_pressed = False
    # Dash is handled on key-down in the event loop via a transient global.
    dash_pressed = getattr(update_game, "dash_requested", False)
    update_game.dash_requested = False
    player.update(dt, friendly_shots, keys, pygame.mouse.get_pos(), firing, dash_pressed, mouse_buttons[0])

    if sector % 5 == 0 and boss is None and sector_kills >= sector_goal:
        boss = Boss(sector)
    if boss is None and sector_kills < sector_goal:
        spawn_timer -= dt
        if spawn_timer <= 0 and len(enemies) < 8 + min(8, sector // 2):
            kind = random.choices([0, 1, 2], [58, 18 + min(sector, 15), 24])[0]
            enemies.append(Enemy(random.randint(45, WIDTH - 45), -35, sector, kind))
            spawn_timer = max(.32, random.uniform(.55, 1.1) - sector * .012)

    for shot in friendly_shots:
        shot.update(dt)
    for shot in enemy_shots:
        shot.update(dt)
    friendly_shots[:] = [s for s in friendly_shots if s.life > 0 and -30 < s.x < WIDTH + 30 and -40 < s.y < HEIGHT + 40]
    enemy_shots[:] = [s for s in enemy_shots if s.life > 0 and -50 < s.x < WIDTH + 50 and -50 < s.y < HEIGHT + 50]

    for enemy in enemies:
        enemy.update(dt, enemy_shots)
        if enemy.y > HEIGHT + 40:
            enemy.hp = 0
            damage_player(8 + sector * .25)

    for shot in friendly_shots[:]:
        if boss and math.hypot(shot.x - boss.x, shot.y - boss.y) < boss.r:
            boss.hp -= shot.damage
            if shot in friendly_shots:
                friendly_shots.remove(shot)
            burst(shot.x, shot.y, PURPLE, 2, 80)
            continue
        for enemy in enemies:
            if enemy.hp > 0 and math.hypot(shot.x - enemy.x, shot.y - enemy.y) < enemy.r + shot.radius:
                enemy.hp -= shot.damage
                if shot in friendly_shots:
                    friendly_shots.remove(shot)
                burst(shot.x, shot.y, shot.color, 3, 90)
                break

    for shot in enemy_shots[:]:
        if math.hypot(shot.x - player.x, shot.y - player.y) < player.radius + shot.radius:
            damage_player(shot.damage)
            if shot in enemy_shots:
                enemy_shots.remove(shot)

    for enemy in enemies:
        if enemy.hp <= 0:
            award_enemy(enemy)
    enemies[:] = [e for e in enemies if e.hp > 0 and e.y < HEIGHT + 60]

    if boss and boss.hp <= 0:
        burst(boss.x, boss.y, PURPLE, 90, 360)
        save_data["credits"] += 350 + sector * 20
        score += 2500 + sector * 100
        boss = None
        next_sector()
    elif boss:
        boss.update(dt, enemy_shots)
    elif sector_kills >= sector_goal and not enemies:
        next_sector()

    for power in powerups:
        power.update(dt)
        if math.hypot(power.x - player.x, power.y - player.y) < 30:
            if power.kind == "repair":
                player.hp = min(player.max_hp, player.hp + player.max_hp * .28)
                toast("HULL REPAIRED")
            elif power.kind == "shield":
                player.shield_time = 5
                toast("SHIELD ONLINE")
            elif power.kind == "overdrive":
                overdrive_timer = 7
                toast("WEAPON OVERDRIVE")
            else:
                save_data["credits"] += 90
                toast("+90 CREDITS")
            burst(power.x, power.y, PowerUp.TYPES[power.kind], 18, 170)
            power.y = HEIGHT + 100
    powerups[:] = [p for p in powerups if p.y < HEIGHT + 40]

    if overdrive_timer > 0:
        player.cooldown = min(player.cooldown, .035)


def draw_background(dt):
    screen.fill(BLACK)
    for star in stars:
        star.update(dt, 1.8 if game_state == "game" else .7)
        star.draw()
    # Decorative orbital rings and distant nebula haze.
    t = pygame.time.get_ticks() / 1000
    for i, color in enumerate(((18, 35, 75), (35, 18, 66), (10, 45, 60))):
        y = int((i * 245 + t * (10 + i * 5)) % (HEIGHT + 220)) - 100
        pygame.draw.ellipse(screen, color, (-280, y, WIDTH + 560, 155), 2)
    for x, y, r, col in ((WIDTH - 150, 170, 120, (20, 30, 90)),
                          (170, 430, 95, (35, 12, 65))):
        pygame.draw.circle(screen, col, (x, y), r, 1)


def draw_hud():
    hud = pygame.Surface((WIDTH, 76), pygame.SRCALPHA)
    hud.fill((6, 10, 25, 228))
    screen.blit(hud, (0, 0))
    draw_text(f"SECTOR {sector:02d} / 30", (24, 17), FONT, WHITE)
    draw_text(f"SCORE {score:08d}", (250, 18), FONT, GOLD)
    draw_text(f"COMBO x{max(1, combo // 4 + 1)}", (500, 20), FONT_SMALL, PINK)
    draw_text(f"CREDITS {save_data['credits']}", (660, 20), FONT_SMALL, CYAN)
    # Player health bar
    x, y, w, h = WIDTH - 310, 23, 230, 15
    rounded_rect((x, y, w, h), (54, 30, 49), 7)
    rounded_rect((x, y, int(w * max(0, player.hp / player.max_hp)), h),
                 GREEN if player.hp > player.max_hp * .35 else RED, 7)
    draw_text(f"HULL {int(player.hp)}/{player.max_hp}", (x + w // 2, 20), FONT_TINY, WHITE, "center")
    draw_text(f"DASH {'READY' if player.dash_cd <= 0 else f'{player.dash_cd:.1f}s'}",
              (WIDTH - 26, 53), FONT_TINY, CYAN if player.dash_cd <= 0 else MUTED, "topright")
    if overdrive_timer > 0:
        draw_text(f"OVERDRIVE {overdrive_timer:.1f}s", (WIDTH // 2, 95), FONT_SMALL, GOLD, "center")


def draw_game():
    for power in powerups:
        power.draw()
    for shot in friendly_shots:
        shot.draw()
    for shot in enemy_shots:
        shot.draw()
    for enemy in enemies:
        enemy.draw()
    if boss:
        boss.draw()
    player.draw()
    draw_hud()
    for particle in particles:
        particle.draw()
    if flash_alpha > 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((255, 30, 55, int(flash_alpha)))
        screen.blit(flash, (0, 0))


def draw_button(rect, label, selected=False, sub=None, color=CYAN):
    panel(rect, selected)
    draw_text(label, (rect.centerx, rect.y + (17 if sub else 24)), FONT, WHITE, "center")
    if sub:
        draw_text(sub, (rect.centerx, rect.y + 49), FONT_TINY, MUTED, "center")


def draw_menu():
    draw_text("GALAXY", (WIDTH // 2, 112), FONT_HUGE, WHITE, "center")
    draw_text("WARE", (WIDTH // 2, 188), FONT_BIG, CYAN, "center")
    draw_text("N O V A   /   F R O N T I E R", (WIDTH // 2, 231), FONT_SMALL, MUTED, "center")
    glow((WIDTH // 2, 165), 180, BLUE, 13)
    labels = [
        ("DEPLOY", "Start a new 30-sector run"),
        ("HANGAR", "Choose your starfighter"),
        ("ARSENAL", "Unlock experimental weapons"),
        ("UPGRADE LAB", "Improve hull, damage and speed"),
        ("EXIT", "Return to desktop"),
    ]
    for i, (name, sub) in enumerate(labels):
        draw_button(pygame.Rect(WIDTH // 2 - 190, 290 + i * 67, 380, 58),
                    name, i == menu_index, sub)
    draw_text(f"BEST SCORE {save_data['best_score']:,}   •   BEST SECTOR {save_data['best_sector']}",
              (WIDTH // 2, 666), FONT_SMALL, MUTED, "center")
    draw_text("WASD / ARROWS MOVE   •   SPACE FIRE   •   SHIFT DASH   •   P PAUSE",
              (WIDTH // 2, 692), FONT_TINY, MUTED, "center")


def draw_hangar():
    draw_text("STARFIGHTER HANGAR", (WIDTH // 2, 65), FONT_BIG, WHITE, "center")
    draw_text("Five frames. Five ways to rewrite the odds.", (WIDTH // 2, 108), FONT_SMALL, MUTED, "center")
    for i, ship in enumerate(SHIPS):
        x = 145 + i * 248
        rect = pygame.Rect(x - 105, 165, 210, 355)
        panel(rect, i == hangar_index)
        glow((x, 255), 50, ship["color"], 18)
        pts = [(x, 205), (x - 39, 305), (x, 281), (x + 39, 305)]
        pygame.draw.polygon(screen, ship["color"], pts)
        pygame.draw.polygon(screen, WHITE, [(x, 223), (x - 9, 275), (x, 267), (x + 9, 275)])
        draw_text(ship["name"], (x, 337), FONT_SMALL, WHITE, "center")
        draw_text(ship["desc"], (x, 366), FONT_TINY, MUTED, "center")
        draw_text(f"HULL {ship['hp']}", (x, 407), FONT_TINY, GREEN, "center")
        draw_text(f"SPEED {ship['speed']}", (x, 430), FONT_TINY, CYAN, "center")
        draw_text(f"DMG x{ship['damage']:.2f}", (x, 453), FONT_TINY, GOLD, "center")
        if i == save_data["ship"]:
            draw_text("EQUIPPED", (x, 493), FONT_SMALL, GREEN, "center")
        elif save_data["credits"] >= ship["cost"]:
            draw_text(f"BUY {ship['cost']} CR", (x, 493), FONT_SMALL, GOLD, "center")
        else:
            draw_text(f"{ship['cost']} CREDITS", (x, 493), FONT_SMALL, RED, "center")
    draw_text("← / → SELECT     ENTER BUY / EQUIP     ESC BACK",
              (WIDTH // 2, 625), FONT_SMALL, MUTED, "center")
    draw_text(f"AVAILABLE CREDITS: {save_data['credits']}", (WIDTH // 2, 663), FONT, GOLD, "center")


def draw_arsenal():
    draw_text("EXPERIMENTAL ARSENAL", (WIDTH // 2, 65), FONT_BIG, WHITE, "center")
    draw_text("Choose the right answer to an unreasonable amount of enemy ships.",
              (WIDTH // 2, 108), FONT_SMALL, MUTED, "center")
    for i, weapon in enumerate(WEAPONS):
        x = 145 + i * 248
        rect = pygame.Rect(x - 105, 165, 210, 355)
        owned = i in save_data["owned_weapons"]
        panel(rect, i == weapon_index)
        glow((x, 240), 48, weapon["color"], 24)
        pygame.draw.circle(screen, weapon["color"], (x, 240), 24, 3)
        for k in range(weapon["shots"]):
            xx = x + (k - (weapon["shots"] - 1) / 2) * 12
            pygame.draw.line(screen, weapon["color"], (int(xx), 215), (int(xx), 265), 4)
        draw_text(weapon["name"], (x, 302), FONT_SMALL, WHITE, "center")
        draw_text(weapon["desc"], (x, 333), FONT_TINY, MUTED, "center")
        draw_text(f"DAMAGE x{weapon['damage']:.2f}", (x, 379), FONT_TINY, GOLD, "center")
        draw_text(f"SHOT LANES {weapon['shots']}", (x, 405), FONT_TINY, CYAN, "center")
        draw_text(f"RATE {weapon['rate']:.2f}s", (x, 431), FONT_TINY, MUTED, "center")
        if save_data["weapon"] == i:
            draw_text("EQUIPPED", (x, 493), FONT_SMALL, GREEN, "center")
        elif owned:
            draw_text("ENTER TO EQUIP", (x, 493), FONT_SMALL, CYAN, "center")
        elif save_data["credits"] >= weapon["cost"]:
            draw_text(f"BUY {weapon['cost']} CR", (x, 493), FONT_SMALL, GOLD, "center")
        else:
            draw_text(f"{weapon['cost']} CREDITS", (x, 493), FONT_SMALL, RED, "center")
    draw_text("← / → SELECT     ENTER BUY / EQUIP     ESC BACK",
              (WIDTH // 2, 625), FONT_SMALL, MUTED, "center")
    draw_text(f"AVAILABLE CREDITS: {save_data['credits']}", (WIDTH // 2, 663), FONT, GOLD, "center")


def draw_upgrades():
    draw_text("UPGRADE LAB", (WIDTH // 2, 65), FONT_BIG, WHITE, "center")
    draw_text("A better ship is built one questionable purchase at a time.",
              (WIDTH // 2, 108), FONT_SMALL, MUTED, "center")
    for i, (key, name, base, desc) in enumerate(UPGRADES):
        y = 160 + i * 105
        lvl = save_data["upgrades"][key]
        cost = base * (lvl + 1)
        rect = pygame.Rect(245, y, 790, 82)
        panel(rect)
        draw_text(f"{i + 1:02d}", (275, y + 24), FONT, CYAN)
        draw_text(name, (325, y + 13), FONT, WHITE)
        draw_text(desc, (325, y + 47), FONT_TINY, MUTED)
        draw_text(f"LV {lvl}", (780, y + 24), FONT, GOLD, "center")
        draw_text("MAX" if lvl >= 12 else f"{cost} CR", (945, y + 24), FONT, GREEN if lvl >= 12 else CYAN, "center")
    draw_text(f"CREDITS {save_data['credits']}", (WIDTH // 2, 605), FONT_MED, GOLD, "center")
    draw_text("Press 1-4 to purchase     •     ESC back", (WIDTH // 2, 657), FONT_SMALL, MUTED, "center")


def draw_overlay(title, subtitle, color=WHITE, third="ENTER to return to menu"):
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((2, 4, 12, 205))
    screen.blit(shade, (0, 0))
    glow((WIDTH // 2, 310), 180, color, 18)
    draw_text(title, (WIDTH // 2, 285), FONT_BIG, color, "center")
    draw_text(subtitle, (WIDTH // 2, 342), FONT, WHITE, "center")
    draw_text(third, (WIDTH // 2, 405), FONT_SMALL, MUTED, "center")


def go_menu():
    global game_state
    game_state = "menu"
    save_game()


def menu_action(index):
    global game_state, hangar_index, weapon_index, running
    if index == 0:
        start_run()
    elif index == 1:
        game_state, hangar_index = "hangar", save_data["ship"]
    elif index == 2:
        game_state, weapon_index = "arsenal", save_data["weapon"]
    elif index == 3:
        game_state = "upgrades"
    else:
        running = False


def click_ui(pos):
    global menu_index, hangar_index, weapon_index
    if game_state == "menu":
        for i in range(5):
            if pygame.Rect(WIDTH // 2 - 190, 290 + i * 67, 380, 58).collidepoint(pos):
                menu_index = i
                menu_action(i)
                return
    elif game_state == "hangar":
        index = round((pos[0] - 145) / 248)
        if 0 <= index < len(SHIPS):
            hangar_index = index
            buy_or_equip_ship(index)
    elif game_state == "arsenal":
        index = round((pos[0] - 145) / 248)
        if 0 <= index < len(WEAPONS):
            weapon_index = index
            buy_or_equip_weapon(index)
    elif game_state == "upgrades":
        for i, (_, _, _, _) in enumerate(UPGRADES):
            if pygame.Rect(245, 160 + i * 105, 790, 82).collidepoint(pos):
                purchase_upgrade(i)
    elif game_state in ("gameover", "victory"):
        go_menu()


def buy_or_equip_ship(index):
    if index == save_data["ship"]:
        toast("FRAME ALREADY EQUIPPED")
        return
    ship = SHIPS[index]
    if save_data["credits"] < ship["cost"]:
        toast("NOT ENOUGH CREDITS")
        return
    save_data["credits"] -= ship["cost"]
    save_data["ship"] = index
    player.reset(keep_health=False)
    save_game()
    toast(f"{ship['name']} ONLINE")


def buy_or_equip_weapon(index):
    if index in save_data["owned_weapons"]:
        save_data["weapon"] = index
        save_game()
        toast(f"{WEAPONS[index]['name']} EQUIPPED")
        return
    cost = WEAPONS[index]["cost"]
    if save_data["credits"] < cost:
        toast("NOT ENOUGH CREDITS")
        return
    save_data["credits"] -= cost
    save_data["owned_weapons"].append(index)
    save_data["weapon"] = index
    save_game()
    toast(f"{WEAPONS[index]['name']} UNLOCKED")


def purchase_upgrade(index):
    key, name, base, _ = UPGRADES[index]
    level = save_data["upgrades"][key]
    if level >= 12:
        toast("UPGRADE AT MAXIMUM")
        return
    cost = base * (level + 1)
    if save_data["credits"] < cost:
        toast("NOT ENOUGH CREDITS")
        return
    save_data["credits"] -= cost
    save_data["upgrades"][key] += 1
    player.reset(keep_health=True)
    save_game()
    toast(f"{name} // LEVEL {level + 1}")


def draw_notice():
    global notice_timer
    if notice_timer > 0:
        notice_timer -= clock.get_time() / 1000
        rect = pygame.Rect(WIDTH // 2 - 230, HEIGHT - 74, 460, 42)
        rounded_rect(rect, (14, 24, 46), 12)
        rounded_rect(rect, CYAN, 12, 1)
        draw_text(notice, rect.center, FONT_SMALL, WHITE, "center")


running = True
while running:
    dt = min(.033, clock.tick(FPS) / 1000)
    for star in stars:
        # Background is drawn per-state below, so update stars here only.
        pass
    dash_this_frame = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if game_state == "menu":
                if event.key in (pygame.K_UP, pygame.K_w):
                    menu_index = (menu_index - 1) % 5
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_index = (menu_index + 1) % 5
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    menu_action(menu_index)
            elif game_state in ("hangar", "arsenal"):
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    if game_state == "hangar":
                        hangar_index = (hangar_index - 1) % len(SHIPS)
                    else:
                        weapon_index = (weapon_index - 1) % len(WEAPONS)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    if game_state == "hangar":
                        hangar_index = (hangar_index + 1) % len(SHIPS)
                    else:
                        weapon_index = (weapon_index + 1) % len(WEAPONS)
                elif event.key == pygame.K_RETURN:
                    if game_state == "hangar":
                        buy_or_equip_ship(hangar_index)
                    else:
                        buy_or_equip_weapon(weapon_index)
                elif event.key == pygame.K_ESCAPE:
                    go_menu()
            elif game_state == "upgrades":
                if pygame.K_1 <= event.key <= pygame.K_4:
                    purchase_upgrade(event.key - pygame.K_1)
                elif event.key == pygame.K_ESCAPE:
                    go_menu()
            elif game_state == "game":
                if event.key in (pygame.K_p, pygame.K_ESCAPE):
                    game_state = "paused"
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    dash_this_frame = True
            elif game_state == "paused":
                if event.key in (pygame.K_p, pygame.K_ESCAPE):
                    game_state = "game"
                elif event.key in (pygame.K_RETURN, pygame.K_m):
                    go_menu()
            elif game_state in ("gameover", "victory") and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                go_menu()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "game":
                pass
            else:
                click_ui(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and game_state == "game":
            dash_this_frame = True

    if game_state == "game":
        update_game.dash_requested = dash_this_frame
        update_game(dt)

    # Update visual effects safely regardless of current state.
    for particle in particles[:]:
        particle.update(dt)
        if particle.life <= 0:
            particles.remove(particle)

    draw_background(dt)
    if game_state == "menu":
        draw_menu()
    elif game_state == "hangar":
        draw_hangar()
    elif game_state == "arsenal":
        draw_arsenal()
    elif game_state == "upgrades":
        draw_upgrades()
    elif game_state == "game":
        # Draw world into a frame, then apply mild screen shake.
        draw_game()
    elif game_state == "paused":
        draw_game()
        draw_overlay("PAUSED", "Your pilot is on a coffee break.", CYAN,
                     "P / ESC resume     •     ENTER / M menu")
    elif game_state == "gameover":
        draw_overlay("SIGNAL LOST", f"Score {score:,}  •  Sector {sector}  •  Credits {save_data['credits']}", RED)
    elif game_state == "victory":
        draw_overlay("FRONTIER CONQUERED", f"30 sectors cleared  •  Final score {score:,}", GOLD)

    if screen_shake > 0 and game_state == "game":
        # Small offset effect without creating an unbounded surface stack.
        frame = screen.copy()
        offset = (random.randint(-int(screen_shake), int(screen_shake)),
                  random.randint(-int(screen_shake), int(screen_shake)))
        screen.fill(BLACK)
        screen.blit(frame, offset)

    draw_notice()
    pygame.display.flip()

save_game()
pygame.quit()
sys.exit()