"""
Catch the Diamonds! - Midpoint Line Drawing Algorithm Game
CSE 423 Lab Assignment 2

Rules:
- Diamonds fall from the top; catch them with the bowl (left/right arrow keys).
- Score +1 per catch. Miss one = Game Over.
- Speed increases gradually.
- Buttons (drawn with midpoint lines via GL_POINTS only):
    - Teal Left Arrow  (top-left)  : Restart
    - Amber Play/Pause (top-center): Toggle pause
    - Red Cross        (top-right) : Print Goodbye + exit
- Press 'c' to toggle Cheat Mode (catcher auto-tracks diamond smoothly).

ALL drawing is done with GL_POINTS through the Midpoint Line Algorithm.
"""

import time
import random
import math
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

# ---------------------------------------------------------------------------
# Window / world configuration
# ---------------------------------------------------------------------------
WIN_W, WIN_H = 800, 600
BTN_H = 60          # height of top button bar
PLAY_AREA_TOP = WIN_H - BTN_H  # y = 540

# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
score = 0
is_game_over = False
is_paused    = False
cheat_mode   = False

# Catcher geometry (pixels)
CATCH_W = 100          # total width of catcher
CATCH_H = 30           # height of the catcher bowl
catcher_x = WIN_W // 2 - CATCH_W // 2   # left edge
CATCHER_Y = 40         # fixed y (bottom of bowl)
CATCHER_SPEED = 300    # pixels per second

# Diamond geometry
DIAM_HALF = 20         # half-size of diamond (top to centre)
diam_x = float(WIN_W // 2)
diam_y = float(PLAY_AREA_TOP - DIAM_HALF)
diam_speed_base = 100.0   # px / sec starting speed
diam_speed = diam_speed_base
diam_color = (1.0, 1.0, 0.0)
SPEED_INCREMENT = 8.0     # added each catch (gradual ramp)
MAX_DIAM_SPEED  = 450.0   # hard cap so the game stays winnable

# Delta-time
last_time = time.time()

# Catcher smooth-movement for cheat mode
catcher_x_f = float(catcher_x)   # float version for smooth movement

# Keys held down
keys_held = set()   # GLUT_KEY_LEFT / GLUT_KEY_RIGHT

# ---------------------------------------------------------------------------
# Midpoint Line Drawing Algorithm – 8-Way Symmetry
# ---------------------------------------------------------------------------

def find_zone(x1, y1, x2, y2):
    """Return zone 0-7 based on delta of (x1,y1)->(x2,y2)."""
    dx = x2 - x1
    dy = y2 - y1
    if abs(dx) >= abs(dy):   # zone 0,3,4,7
        if dx >= 0 and dy >= 0:
            return 0
        elif dx < 0 and dy >= 0:
            return 3
        elif dx < 0 and dy < 0:
            return 4
        else:
            return 7
    else:                     # zone 1,2,5,6
        if dx >= 0 and dy >= 0:
            return 1
        elif dx < 0 and dy >= 0:
            return 2
        elif dx < 0 and dy < 0:
            return 5
        else:
            return 6


def _to_zone0(x, y, zone):
    """Convert point from given zone to Zone-0 coordinates."""
    if zone == 0: return  x,  y
    if zone == 1: return  y,  x
    if zone == 2: return  y, -x
    if zone == 3: return -x,  y
    if zone == 4: return -x, -y
    if zone == 5: return -y, -x
    if zone == 6: return -y,  x
    if zone == 7: return  x, -y
    return x, y


def _from_zone0(x, y, zone):
    """Convert Zone-0 point back to original zone coordinates."""
    if zone == 0: return  x,  y
    if zone == 1: return  y,  x
    if zone == 2: return -y,  x
    if zone == 3: return -x,  y
    if zone == 4: return -x, -y
    if zone == 5: return -y, -x
    if zone == 6: return  y, -x
    if zone == 7: return  x, -y
    return x, y


def draw_line(x1, y1, x2, y2, color=(1.0, 1.0, 1.0)):
    """
    Draw a line from (x1,y1) to (x2,y2) using the Midpoint algorithm.
    Only GL_POINTS is used as the primitive.
    """
    x1, y1, x2, y2 = int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2))
    zone = find_zone(x1, y1, x2, y2)

    # Convert endpoints to Zone-0
    ax, ay = _to_zone0(x1, y1, zone)
    bx, by = _to_zone0(x2, y2, zone)

    # Ensure left-to-right in zone 0
    if ax > bx:
        ax, ay, bx, by = bx, by, ax, ay

    dx = bx - ax
    dy = by - ay
    d  = 2 * dy - dx
    incE  = 2 * dy
    incNE = 2 * (dy - dx)

    cx, cy = ax, ay
    glColor3f(*color)
    glBegin(GL_POINTS)
    while cx <= bx:
        ox, oy = _from_zone0(cx, cy, zone)
        glVertex2i(ox, oy)
        if d > 0:
            d += incNE
            cy += 1
        else:
            d += incE
        cx += 1
    glEnd()


# ---------------------------------------------------------------------------
# Shape Builders (all via draw_line -> GL_POINTS)
# ---------------------------------------------------------------------------

def draw_diamond(cx, cy, half, color):
    """Rhombus: top, right, bottom, left vertices."""
    t  = (cx,        cy + half)
    r  = (cx + half, cy)
    b  = (cx,        cy - half)
    l  = (cx - half, cy)
    draw_line(*t, *r, color)
    draw_line(*r, *b, color)
    draw_line(*b, *l, color)
    draw_line(*l, *t, color)


def draw_catcher(cx, cy, w, h, color):
    """
    Open trapezoidal bowl.
    cx, cy = left edge, bottom of bowl
    Shape: left wall up, bottom, right wall up (open top).
    Actually a rectangular open-top trough for simplicity.
    """
    # Bottom edge
    draw_line(cx,     cy,     cx + w, cy,     color)
    # Left wall
    draw_line(cx,     cy,     cx,     cy + h, color)
    # Right wall
    draw_line(cx + w, cy,     cx + w, cy + h, color)
    # Left flare (outward lip)
    draw_line(cx,       cy + h, cx - 10, cy + h + 10, color)
    # Right flare (outward lip)
    draw_line(cx + w,   cy + h, cx + w + 10, cy + h + 10, color)


def draw_left_arrow_button(cx, cy, size, color):
    """
    Left-arrow icon centred at (cx, cy).
    Arrow: shaft + two diagonal lines for arrowhead.
    """
    hw = size // 2
    # Horizontal shaft
    draw_line(cx - hw, cy, cx + hw, cy, color)
    # Arrowhead top
    draw_line(cx - hw, cy, cx - hw + size // 3, cy + size // 3, color)
    # Arrowhead bottom
    draw_line(cx - hw, cy, cx - hw + size // 3, cy - size // 3, color)


def draw_pause_button(cx, cy, size, color):
    """Two vertical bars."""
    hw = size // 4
    hh = size // 2
    # Left bar
    draw_line(cx - hw - 3, cy - hh, cx - hw - 3, cy + hh, color)
    draw_line(cx - hw,     cy - hh, cx - hw,     cy + hh, color)
    draw_line(cx - hw - 3, cy - hh, cx - hw,     cy - hh, color)
    draw_line(cx - hw - 3, cy + hh, cx - hw,     cy + hh, color)
    # Right bar
    draw_line(cx + hw,     cy - hh, cx + hw,     cy + hh, color)
    draw_line(cx + hw + 3, cy - hh, cx + hw + 3, cy + hh, color)
    draw_line(cx + hw,     cy - hh, cx + hw + 3, cy - hh, color)
    draw_line(cx + hw,     cy + hh, cx + hw + 3, cy + hh, color)


def draw_play_button(cx, cy, size, color):
    """Rightward triangle."""
    hh = size // 2
    draw_line(cx - hh, cy - hh, cx - hh, cy + hh, color)
    draw_line(cx - hh, cy + hh, cx + hh, cy,       color)
    draw_line(cx + hh, cy,      cx - hh, cy - hh,  color)


def draw_cross_button(cx, cy, size, color):
    """X shape."""
    hw = size // 2
    draw_line(cx - hw, cy - hw, cx + hw, cy + hw, color)
    draw_line(cx + hw, cy - hw, cx - hw, cy + hw, color)


def draw_button_backgrounds():
    """Draw coloured rectangular borders around each button using midpoint lines."""
    # Dividers between button regions
    glColor3f(0.3, 0.3, 0.3)
    # Top bar background (draw border lines)
    # Horizontal separator
    draw_line(0, PLAY_AREA_TOP, WIN_W, PLAY_AREA_TOP, (0.35, 0.35, 0.4))
    # Vertical separator 1/3
    draw_line(WIN_W // 3, PLAY_AREA_TOP, WIN_W // 3, WIN_H, (0.35, 0.35, 0.4))
    # Vertical separator 2/3
    draw_line(2 * WIN_W // 3, PLAY_AREA_TOP, 2 * WIN_W // 3, WIN_H, (0.35, 0.35, 0.4))


# Button hit-area constants (pixel bounding boxes)
BTN_RESTART_X1 = 0
BTN_RESTART_X2 = WIN_W // 3
BTN_PAUSE_X1   = WIN_W // 3
BTN_PAUSE_X2   = 2 * WIN_W // 3
BTN_EXIT_X1    = 2 * WIN_W // 3
BTN_EXIT_X2    = WIN_W
BTN_Y1         = PLAY_AREA_TOP
BTN_Y2         = WIN_H

BTN_CY = PLAY_AREA_TOP + BTN_H // 2   # vertical centre of button row
BTN_ICON_SIZE = 24


# ---------------------------------------------------------------------------
# Utility – random bright colour
# ---------------------------------------------------------------------------
def random_bright_color():
    """Return a random (r,g,b) tuple with at least one channel near max."""
    hue = random.uniform(0, 360)
    # HSV -> RGB with S=1, V=1
    h = hue / 60.0
    i = int(h)
    f = h - i
    p, q, t = 0.0, 1 - f, f
    rgb_map = [
        (1.0, t,   p),
        (q,   1.0, p),
        (p,   1.0, t),
        (p,   q,   1.0),
        (t,   p,   1.0),
        (1.0, p,   q),
    ]
    return rgb_map[i % 6]


# ---------------------------------------------------------------------------
# Game-management helpers
# ---------------------------------------------------------------------------

def spawn_diamond():
    """Reset diamond to a random x at the top of the play area."""
    global diam_x, diam_y, diam_color
    margin = DIAM_HALF + 20
    diam_x = float(random.randint(margin, WIN_W - margin))
    diam_y = float(PLAY_AREA_TOP - DIAM_HALF - 5)
    diam_color = random_bright_color()


def restart_game():
    """Reset all game state."""
    global score, is_game_over, is_paused, cheat_mode
    global catcher_x, catcher_x_f, diam_speed
    score        = 0
    is_game_over = False
    is_paused    = False
    cheat_mode   = False
    diam_speed   = diam_speed_base
    catcher_x    = WIN_W // 2 - CATCH_W // 2
    catcher_x_f  = float(catcher_x)
    spawn_diamond()
    print("Starting Over")


# ---------------------------------------------------------------------------
# AABB Collision Detection
# ---------------------------------------------------------------------------

def has_collided(b1x, b1y, b1w, b1h, b2x, b2y, b2w, b2h):
    return (b1x < b2x + b2w and
            b1x + b1w > b2x and
            b1y < b2y + b2h and
            b1y + b1h > b2y)


# ---------------------------------------------------------------------------
# OpenGL Callbacks
# ---------------------------------------------------------------------------

def display():
    glClear(GL_COLOR_BUFFER_BIT)
    glClearColor(0.07, 0.07, 0.12, 1.0)
    glPointSize(2.0)

    # --- Button bar ---
    draw_button_backgrounds()
    btn1cx = BTN_RESTART_X1 + (BTN_RESTART_X2 - BTN_RESTART_X1) // 2
    btn2cx = BTN_PAUSE_X1   + (BTN_PAUSE_X2   - BTN_PAUSE_X1)   // 2
    btn3cx = BTN_EXIT_X1    + (BTN_EXIT_X2    - BTN_EXIT_X1)     // 2

    draw_left_arrow_button(btn1cx, BTN_CY, BTN_ICON_SIZE, (0.0, 0.9, 0.9))   # teal
    if is_paused:
        draw_play_button(btn2cx,  BTN_CY, BTN_ICON_SIZE, (1.0, 0.75, 0.0))   # amber
    else:
        draw_pause_button(btn2cx, BTN_CY, BTN_ICON_SIZE, (1.0, 0.75, 0.0))   # amber
    draw_cross_button(btn3cx,     BTN_CY, BTN_ICON_SIZE, (0.9, 0.2, 0.2))    # red

    # --- Catcher ---
    if is_game_over:
        catcher_color = (0.9, 0.1, 0.1)   # red when game over
    else:
        catcher_color = (0.9, 0.9, 0.95)  # normal white-ish

    draw_catcher(catcher_x, CATCHER_Y, CATCH_W, CATCH_H, catcher_color)

    # --- Diamond (only when not game over) ---
    if not is_game_over:
        draw_diamond(int(diam_x), int(diam_y), DIAM_HALF, diam_color)

    # --- Score HUD ---
    # Draw tiny score indicator using a line-segment tick marks pattern
    # (text rendering requires GLUT fonts which is allowed as it is not a primitive)
    glColor3f(0.8, 0.8, 0.8)
    glRasterPos2i(10, 10)
    for ch in f"Score: {score}":
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    if is_game_over:
        glColor3f(0.9, 0.2, 0.2)
        glRasterPos2i(WIN_W // 2 - 80, PLAY_AREA_TOP // 2)
        for ch in "GAME OVER":
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    if is_paused and not is_game_over:
        glColor3f(1.0, 0.75, 0.0)
        glRasterPos2i(WIN_W // 2 - 30, PLAY_AREA_TOP // 2)
        for ch in "PAUSED":
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    if cheat_mode and not is_game_over:
        glColor3f(0.4, 1.0, 0.6)
        glRasterPos2i(WIN_W - 130, 10)
        for ch in "CHEAT ON":
            glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    glutSwapBuffers()


def update(value):
    global diam_x, diam_y, diam_speed, score, is_game_over
    global catcher_x, catcher_x_f, last_time

    now = time.time()
    dt  = now - last_time
    dt  = min(dt, 0.05)   # cap at 50ms to avoid huge jumps on lag
    last_time = now

    if not is_paused and not is_game_over:
        # --- Cheat mode: smooth-track the diamond ---
        if cheat_mode:
            target = diam_x - CATCH_W / 2
            diff   = target - catcher_x_f
            move   = CATCHER_SPEED * 2 * dt   # cheat mode moves faster
            if abs(diff) <= move:
                catcher_x_f = target
            else:
                catcher_x_f += move if diff > 0 else -move
            catcher_x_f = max(0.0, min(float(WIN_W - CATCH_W), catcher_x_f))
            catcher_x   = int(catcher_x_f)
        else:
            # --- Keyboard-held movement ---
            if GLUT_KEY_LEFT in keys_held:
                catcher_x_f -= CATCHER_SPEED * dt
            if GLUT_KEY_RIGHT in keys_held:
                catcher_x_f += CATCHER_SPEED * dt
            catcher_x_f = max(0.0, min(float(WIN_W - CATCH_W), catcher_x_f))
            catcher_x   = int(catcher_x_f)

        # --- Move diamond down ---
        diam_y -= diam_speed * dt

        # --- Collision check ---
        diam_box_x = diam_x - DIAM_HALF
        diam_box_y = diam_y - DIAM_HALF
        catch_box_x = float(catcher_x)
        catch_box_y = float(CATCHER_Y)

        if has_collided(diam_box_x, diam_box_y, DIAM_HALF * 2, DIAM_HALF * 2,
                        catch_box_x, catch_box_y, float(CATCH_W), float(CATCH_H + 15)):
            score += 1
            diam_speed = min(diam_speed + SPEED_INCREMENT, MAX_DIAM_SPEED)
            print(f"Score: {score}")
            spawn_diamond()

        # --- Missed diamond ---
        elif diam_y + DIAM_HALF < 0:
            is_game_over = True
            print(f"Game Over! Final Score: {score}")

    glutPostRedisplay()
    glutTimerFunc(16, update, 0)   # ~60 FPS


def keyboard_down(key, x, y):
    global cheat_mode
    if isinstance(key, bytes):
        key = key.decode('utf-8', errors='ignore')
    if key.lower() == 'c':
        cheat_mode = not cheat_mode


def special_down(key, x, y):
    keys_held.add(key)


def special_up(key, x, y):
    keys_held.discard(key)


def mouse_click(button, state, x, y):
    """Handle mouse clicks on the top button bar."""
    global is_paused, is_game_over
    if button != GLUT_LEFT_BUTTON or state != GLUT_DOWN:
        return
    # OpenGL y is flipped vs GLUT mouse y
    gy = WIN_H - y
    # Only respond to clicks in the button bar
    if gy < BTN_Y1 or gy > BTN_Y2:
        return
    if BTN_RESTART_X1 <= x < BTN_RESTART_X2:
        restart_game()
    elif BTN_PAUSE_X1 <= x < BTN_PAUSE_X2:
        if not is_game_over:
            is_paused = not is_paused
    elif BTN_EXIT_X1 <= x < BTN_EXIT_X2:
        print(f"Goodbye! Final Score: {score}")
        glutLeaveMainLoop()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    global last_time
    spawn_diamond()
    last_time = time.time()

    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
    glutInitWindowSize(WIN_W, WIN_H)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"Catch the Diamonds! - Midpoint Line Algorithm")

    glClearColor(0.07, 0.07, 0.12, 1.0)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    glutDisplayFunc(display)
    glutTimerFunc(0, update, 0)
    glutKeyboardFunc(keyboard_down)
    glutSpecialFunc(special_down)
    glutSpecialUpFunc(special_up)
    glutMouseFunc(mouse_click)

    glutMainLoop()


if __name__ == "__main__":
    main()
