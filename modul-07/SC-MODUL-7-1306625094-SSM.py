
import pygame
import math
import struct

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

# Ukuran layar
WIDTH = 1050
HEIGHT = 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SIMULASI BILIARD")

# Warna
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (20, 110, 55)
DARK_GREEN = (10, 65, 35)
RED = (220, 40, 40)
BLUE = (40, 100, 230)
YELLOW = (245, 210, 40)

# Font
font = pygame.font.SysFont("Arial", 18)
small_font = pygame.font.SysFont("Arial", 14)
title_font = pygame.font.SysFont("Arial", 24, bold=True)

# Meja
TABLE = pygame.Rect(50, 60, 950, 470)
BALL_RADIUS = 13

# Posisi awal bola putih
START_X = 220
START_Y = 295

# Lubang meja
pockets = [
    (55, 60), (520, 60), (995, 60),
    (55, 530), (520, 530), (995, 530)
]

# Massa dan gesekan
BALL_MASS = 1.0
FRICTION = 0.992

# Membuat suara
def make_sound(frequency, duration, volume):
    sample_rate = 44100
    samples = int(sample_rate * duration)
    sound_data = bytearray()

    for i in range(samples):
        t = i / sample_rate
        fade = (1 - i / samples) ** 3

        value = int(
            32767 * volume * fade *
            math.sin(2 * math.pi * frequency * t)
        )

        sound_data.extend(struct.pack("<h", value))

    return pygame.mixer.Sound(buffer=bytes(sound_data))


hit_sound = make_sound(500, 0.12, 0.5)
collision_sound = make_sound(250, 0.10, 0.6)
pocket_sound = make_sound(180, 0.25, 0.5)


# Kelas bola
class Ball:
    def __init__(self, x, y, color):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.color = color
        self.mass = BALL_MASS
        self.active = True

    def move(self):
        if not self.active:
            return

        self.x += self.vx
        self.y += self.vy

        self.vx *= FRICTION
        self.vy *= FRICTION

        if abs(self.vx) < 0.04:
            self.vx = 0

        if abs(self.vy) < 0.04:
            self.vy = 0

    def draw(self):
        if self.active:
            pygame.draw.circle(
                screen,
                self.color,
                (int(self.x), int(self.y)),
                BALL_RADIUS
            )

            pygame.draw.circle(
                screen,
                WHITE,
                (int(self.x - 4), int(self.y - 4)),
                3
            )


# Membuat bola
cue_ball = Ball(START_X, START_Y, WHITE)

balls = [
    cue_ball,
    Ball(750, 270, RED),
    Ball(800, 295, BLUE),
    Ball(750, 320, YELLOW)
]

# Variabel permainan
running = True
dragging = False
mouse_position = (0, 0)

last_before = 0.0
last_after = 0.0

message = "Tarik mouse dari bola putih untuk memukul"

clock = pygame.time.Clock()


# Menghitung momentum
def total_momentum():
    px = 0
    py = 0

    for ball in balls:
        if ball.active:
            px += ball.mass * ball.vx
            py += ball.mass * ball.vy

    return math.sqrt(px**2 + py**2)


# Tumbukan antarbola
def collision(ball1, ball2):
    global last_before, last_after, message

    if not ball1.active or not ball2.active:
        return

    dx = ball2.x - ball1.x
    dy = ball2.y - ball1.y

    distance = math.sqrt(dx**2 + dy**2)

    if distance == 0:
        return

    if distance < BALL_RADIUS * 2:

        nx = dx / distance
        ny = dy / distance

        relative_velocity = (
            (ball1.vx - ball2.vx) * nx
            + (ball1.vy - ball2.vy) * ny
        )

        if relative_velocity > 0:

            last_before = total_momentum()

            impulse = (
                2 * relative_velocity /
                (1 / ball1.mass + 1 / ball2.mass)
            )

            ball1.vx -= impulse * nx / ball1.mass
            ball1.vy -= impulse * ny / ball1.mass

            ball2.vx += impulse * nx / ball2.mass
            ball2.vy += impulse * ny / ball2.mass

            last_after = total_momentum()

            message = "Bola mengalami tumbukan!"

            collision_sound.play()

        # Memisahkan posisi bola
        overlap = BALL_RADIUS * 2 - distance

        ball1.x -= nx * overlap / 2
        ball1.y -= ny * overlap / 2

        ball2.x += nx * overlap / 2
        ball2.y += ny * overlap / 2


# Pantulan dinding
def wall_collision(ball):
    if not ball.active:
        return

    if ball.x - BALL_RADIUS < TABLE.left:
        ball.x = TABLE.left + BALL_RADIUS
        ball.vx = abs(ball.vx)
        collision_sound.play()

    elif ball.x + BALL_RADIUS > TABLE.right:
        ball.x = TABLE.right - BALL_RADIUS
        ball.vx = -abs(ball.vx)
        collision_sound.play()

    if ball.y - BALL_RADIUS < TABLE.top:
        ball.y = TABLE.top + BALL_RADIUS
        ball.vy = abs(ball.vy)
        collision_sound.play()

    elif ball.y + BALL_RADIUS > TABLE.bottom:
        ball.y = TABLE.bottom - BALL_RADIUS
        ball.vy = -abs(ball.vy)
        collision_sound.play()


# Memeriksa bola masuk lubang
def check_pocket(ball):
    global message

    if not ball.active:
        return

    for px, py in pockets:

        distance = math.sqrt(
            (ball.x - px)**2 +
            (ball.y - py)**2
        )

        if distance < 23:

            pocket_sound.play()

            if ball == cue_ball:

                # Bola putih kembali ke posisi awal
                ball.x = START_X
                ball.y = START_Y
                ball.vx = 0
                ball.vy = 0
                ball.active = True

                message = "Bola putih kembali ke posisi awal!"

            else:

                # Bola sasaran menghilang
                ball.active = False
                ball.vx = 0
                ball.vy = 0

                message = "Bola masuk ke lubang!"

            break


# Menggambar meja
def draw_table():
    screen.fill(DARK_GREEN)

    pygame.draw.rect(screen, GREEN, TABLE)
    pygame.draw.rect(screen, WHITE, TABLE, 3)

    # Lubang meja
    for px, py in pockets:
        pygame.draw.circle(
            screen,
            BLACK,
            (px, py),
            23
        )

    # Garis tengah
    pygame.draw.line(
        screen,
        WHITE,
        (520, 60),
        (520, 530),
        1
    )


# Menggambar arah pukulan
def draw_aiming():

    if dragging:

        start_x = int(cue_ball.x)
        start_y = int(cue_ball.y)

        mouse_x, mouse_y = mouse_position

        dx = start_x - mouse_x
        dy = start_y - mouse_y

        distance = math.sqrt(dx**2 + dy**2)

        if distance > 0:

            # Vektor arah
            nx = dx / distance
            ny = dy / distance

            # Panjang garis bidik
            line_length = min(distance, 150)

            end_x = start_x + nx * line_length
            end_y = start_y + ny * line_length

            # Garis bidik kuning
            pygame.draw.line(
                screen,
                YELLOW,
                (start_x, start_y),
                (int(end_x), int(end_y)),
                3
             # Memeriksa kemenangan
    game_won = all(
        not ball.active for ball in balls[1:]
    )   )

            # Membuat panah merah
            arrow_size = 12

            left_x = end_x - arrow_size * nx + 6 * ny
            left_y = end_y - arrow_size * ny - 6 * nx

            right_x = end_x - arrow_size * nx - 6 * ny
            right_y = end_y - arrow_size * ny + 6 * nx

            pygame.draw.polygon(
                screen,
                RED,
                [
                    (int(end_x), int(end_y)),
                    (int(left_x), int(left_y)),
                    (int(right_x), int(right_y))
                ]
            )

            # Lingkaran penanda arah
            pygame.draw.circle(
                screen,
                YELLOW,
                (int(end_x), int(end_y)),
                5,
                2
            )


# Informasi permainan
def draw_information():

    title = title_font.render(
        "SIMULASI BILIARD - KONSERVASI MOMENTUM",
        True,
        WHITE
    )

    screen.blit(title, (50, 15))

    info = font.render(message, True, WHITE)
    screen.blit(info, (50, 545))

    before = small_font.render(
        f"Momentum sebelum: {last_before:.2f} kg.m/s",
        True,
        WHITE
    )

    after = small_font.render(
        f"Momentum sesudah: {last_after:.2f} kg.m/s",
        True,
        WHITE
    )

    screen.blit(before, (50, 570))
    screen.blit(after, (530, 570))
  game_won = False

# PROGRAM UTAMA
while running:

    clock.tick(60)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1:

                mx, my = event.pos

                distance = math.sqrt(
                    (cue_ball.x - mx)**2 +
                    (cue_ball.y - my)**2
                )

                all_stopped = all(
                    abs(ball.vx) < 0.1 and
                    abs(ball.vy) < 0.1
                    for ball in balls if ball.active
                )

                if (
                    cue_ball.active
                    and distance < BALL_RADIUS * 2
                    and all_stopped
                ):

                    dragging = True
                    mouse_position = event.pos

        elif event.type == pygame.MOUSEMOTION:

            if dragging:
                mouse_position = event.pos

        elif event.type == pygame.MOUSEBUTTONUP:

            if event.button == 1 and dragging:

                dx = cue_ball.x - event.pos[0]
                dy = cue_ball.y - event.pos[1]

                cue_ball.vx = dx * 0.12
                cue_ball.vy = dy * 0.12

                dragging = False

                message = "Bola putih dipukul!"

                hit_sound.play()

    # Gerakan bola
    for ball in balls:
        ball.move()
        wall_collision(ball)
        check_pocket(ball)

    # Tumbukan antarbola
    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            collision(balls[i], balls[j])

    # Menggambar objek
    draw_table()

    # Menggambar garis dan panah
    draw_aiming()

    # Menggambar bola
    for ball in balls:
        ball.draw()

    # Informasi permainan
    draw_information()

    pygame.display.update()


def draw_win_screen():

    # Latar transparan
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(210)
    overlay.fill(BLACK)

    screen.blit(overlay, (0, 0))

    # Tulisan kemenangan
    win_font = pygame.font.SysFont("Arial", 55, bold=True)
    sub_font = pygame.font.SysFont("Arial", 27)
    button_font = pygame.font.SysFont("Arial", 22, bold=True)

    title = win_font.render(
        "SELAMAT!",
        True,
        YELLOW
    )

    subtitle = sub_font.render(
        "KAMU BERHASIL MENANG!",
        True,
        WHITE
    )

    button_text = button_font.render(
        "MAIN LAGI",
        True,
        WHITE
    )

    screen.blit(
        title,
        title.get_rect(center=(WIDTH // 2, 220))
    )

    screen.blit(
        subtitle,
        subtitle.get_rect(center=(WIDTH // 2, 290))
    )

    # Tombol main lagi
    button_rect = pygame.Rect(425, 350, 200, 55)

    pygame.draw.rect(
        screen,
        GREEN,
        button_rect,
        border_radius=12
    )

    screen.blit(
        button_text,
        button_text.get_rect(center=button_rect.center)
    )

    return button_rect


pygame.quit()


