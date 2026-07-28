import pyray as rl
import math
from collections import namedtuple

SCREEN_W = 1920
SCREEN_H = 1080
PAD = 3

Cell = namedtuple("Cell", ["x", "y", "width", "height", "fs"])

def cell_rect(c):
    return rl.Rectangle(c.x, c.y, c.width, c.height)

# ── display data structs ──────────────────────────────────────────────────────

ButtonData = namedtuple("ButtonData", ["label", "hovered", "pressed"])
SliderData = namedtuple("SliderData", ["value", "hovered", "dragging"])
KnobData   = namedtuple("KnobData",   ["label", "value", "dragging"])
ToggleData = namedtuple("ToggleData", ["label", "active", "hovered"])

# ── default draw hooks — return (w_quants, h_quants) used ────────────────────

def default_button_draw(cell, data, q):
    bg = rl.Color(180, 200, 240, 255) if data.hovered else rl.Color(210, 220, 240, 255)
    rl.draw_rectangle_rec(cell_rect(cell), bg)
    rl.draw_rectangle_lines_ex(cell_rect(cell), 1, rl.Color(80, 80, 120, 255))
    tw = rl.measure_text(data.label, cell.fs)
    rl.draw_text(data.label,
        int(cell.x + (cell.width  - tw) // 2),
        int(cell.y + (cell.height - cell.fs) // 2),
        cell.fs, rl.BLACK)
    # report back full cell
    w = (cell.width  + PAD * 2) // q
    h = (cell.height + PAD * 2) // q
    return (w, h)

def default_slider_draw(cell, data, q):
    rl.draw_rectangle_rec(cell_rect(cell), rl.Color(220, 220, 230, 255))
    fill_w = int(cell.width * data.value)
    rl.draw_rectangle(int(cell.x), int(cell.y), fill_w, int(cell.height),
                      rl.Color(60, 100, 200, 255) if data.dragging else rl.Color(80, 140, 220, 255))
    rl.draw_rectangle_lines_ex(cell_rect(cell), 1, rl.Color(80, 80, 120, 255))
    label = f"{data.value:.2f}"
    tw = rl.measure_text(label, cell.fs)
    rl.draw_text(label,
        int(cell.x + (cell.width  - tw) // 2),
        int(cell.y + (cell.height - cell.fs) // 2),
        cell.fs, rl.BLACK)
    w = (cell.width  + PAD * 2) // q
    h = (cell.height + PAD * 2) // q
    return (w, h)

def default_knob_draw(cell, data, q):
    cx = int(cell.x + cell.width  // 2)
    cy = int(cell.y + cell.height // 2)
    r  = int(min(cell.width, cell.height) // 2 - 2)
    rl.draw_circle(cx, cy, r, rl.Color(60, 60, 80, 255))
    angle = math.pi * 0.75 + data.value * math.pi * 1.5
    ix = int(cx + math.cos(angle) * (r - 3))
    iy = int(cy + math.sin(angle) * (r - 3))
    rl.draw_line(cx, cy, ix, iy, rl.Color(255, 220, 80, 255))
    rl.draw_circle_lines(cx, cy, r, rl.Color(180, 180, 200, 255))
    lfs = max(10, cell.fs // 2)
    tw  = rl.measure_text(data.label, lfs)
    rl.draw_text(data.label,
        int(cell.x + (cell.width - tw) // 2),
        int(cell.y + cell.height - lfs),
        lfs, rl.DARKGRAY)
    w = (cell.width  + PAD * 2) // q
    h = (cell.height + PAD * 2) // q
    return (w, h)

def default_toggle_draw(cell, data, q):
    if data.active:
        bg = rl.Color(80, 180, 80, 255)
    elif data.hovered:
        bg = rl.Color(180, 220, 180, 255)
    else:
        bg = rl.Color(210, 220, 210, 255)
    rl.draw_rectangle_rec(cell_rect(cell), bg)
    rl.draw_rectangle_lines_ex(cell_rect(cell), 1, rl.Color(60, 100, 60, 255))
    tw = rl.measure_text(data.label, cell.fs)
    rl.draw_text(data.label,
        int(cell.x + (cell.width  - tw) // 2),
        int(cell.y + (cell.height - cell.fs) // 2),
        cell.fs, rl.BLACK)
    w = (cell.width  + PAD * 2) // q
    h = (cell.height + PAD * 2) // q
    return (w, h)

# ── grid ──────────────────────────────────────────────────────────────────────

class Grid:
    def __init__(self):
        self.ox = self.oy = 0
        self.q  = 16
        self.cols = 20
        self.cx = self.cy = 0
        self.min_y    = 0
        self.occupied = set()

    def setup(self, ox, oy, quant, cols=1.0):
        if isinstance(ox, float): ox = int(ox * SCREEN_W)
        if isinstance(oy, float): oy = int(oy * SCREEN_H)
        self.ox, self.oy = ox, oy
        self.q = quant
        if isinstance(cols, float):
            remaining = SCREEN_W - ox
            cols = max(1, int((remaining * cols) // quant))
        self.cols = cols
        self.cx = self.cy = 0
        self.min_y    = 0
        self.occupied = set()

    def _mark(self, qx, qy, w, h):
        for dy in range(h):
            for dx in range(w):
                self.occupied.add((qx+dx, qy+dy))

    def _find_cursor(self):
        x = self.cx
        y = max(self.cy, self.min_y)
        while True:
            if x >= self.cols: x = 0; y += 1; continue
            if (x, y) not in self.occupied: break
            x += 1
        self.cx, self.cy = x, y

    def _advance(self, qx, qy, w, h):
        self.cx = qx + w
        self.cy = qy
        if self.cx >= self.cols:
            self.cx = 0
            self.cy = qy + h

    def _cell(self, qx, qy, w, h):
        return Cell(
            x      = self.ox + qx * self.q + PAD,
            y      = self.oy + qy * self.q + PAD,
            width  = w * self.q - PAD * 2,
            height = h * self.q - PAD * 2,
            fs     = self.q * 2
        )

    def get(self, w, h):
        self._find_cursor()
        qx, qy = self.cx, self.cy
        self._mark(qx, qy, w, h)
        self._advance(qx, qy, w, h)
        return self._cell(qx, qy, w, h)

    def getrow(self, h):
        self._find_cursor()
        qx, qy = self.cx, self.cy
        w = self.cols - qx
        self._mark(qx, qy, w, h)
        self._advance(qx, qy, w, h)
        return self._cell(qx, qy, w, h)

    # ── new: reserve a max budget, draw fn reports actual used ───────────────
    def getdyn(self, max_w, max_h):
        """Returns (cell, commit_fn). Call commit_fn(w_used, h_used) after drawing."""
        self._find_cursor()
        qx, qy = self.cx, self.cy
        cell = self._cell(qx, qy, max_w, max_h)

        def commit(w_used, h_used):
            w_used = max(1, min(w_used, max_w))
            h_used = max(1, min(h_used, max_h))
            self._mark(qx, qy, w_used, h_used)
            self._advance(qx, qy, w_used, h_used)

        return cell, commit

    def place(self, label, h=4):
        measured = rl.measure_text(label, self.q * 2)
        w = max(6, measured // self.q + 2)
        return self.get(w, h)

    def place_fixed(self, w, h):
        return self.get(w, h)

    def movetofreerow(self):
        if self.occupied:
            max_occ_y = max(qy for (_, qy) in self.occupied)
        else:
            max_occ_y = self.cy
        self.min_y = max_occ_y + 1
        self.cx = 0
        self.cy = self.min_y

    def upper_right(self):
        return (self.ox + self.cols * self.q, self.oy)

# ── widget system ─────────────────────────────────────────────────────────────

class Widgets:
    def __init__(self):
        self._btn_hooks    = {}
        self._slider_hooks = {}
        self._knob_hooks   = {}
        self._toggle_hooks = {}
        self._knob_drag    = {}
        self._slider_drag  = {}
        self._toggle_state = {}

    def set_button_draw(self, label, fn):  self._btn_hooks[label]    = fn
    def set_slider_draw(self, label, fn):  self._slider_hooks[label] = fn
    def set_knob_draw(self, label, fn):    self._knob_hooks[label]   = fn
    def set_toggle_draw(self, label, fn):  self._toggle_hooks[label] = fn

    # each widget: accepts either a plain Cell (old style) or (cell, commit) from getdyn
    def _resolve(self, cell_or_pair):
        if isinstance(cell_or_pair, tuple) and len(cell_or_pair) == 2 and callable(cell_or_pair[1]):
            return cell_or_pair[0], cell_or_pair[1]
        return cell_or_pair, None   # commit is None → already committed by get/getrow

    def button(self, cell_or_pair, label, clicked_log):
        cell, commit = self._resolve(cell_or_pair)
        mx, my = rl.get_mouse_x(), rl.get_mouse_y()
        hovered = rl.check_collision_point_rec(rl.Vector2(mx, my), cell_rect(cell))
        pressed = hovered and rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)
        if pressed:
            clicked_log[0] = label
        draw = self._btn_hooks.get(label, default_button_draw)
        used = draw(cell, ButtonData(label=label, hovered=hovered, pressed=pressed), cell.fs // 2)
        if commit and used:
            commit(*used)

    def slider(self, cell_or_pair, label, value):
        cell, commit = self._resolve(cell_or_pair)
        mx, my = rl.get_mouse_x(), rl.get_mouse_y()
        hovered  = rl.check_collision_point_rec(rl.Vector2(mx, my), cell_rect(cell))
        dragging = self._slider_drag.get(label, False)
        if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT) and hovered:
            self._slider_drag[label] = True
            dragging = True
        if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT):
            self._slider_drag[label] = False
            dragging = False
        if dragging:
            value = max(0.0, min(1.0, (mx - cell.x) / cell.width))
        draw = self._slider_hooks.get(label, default_slider_draw)
        used = draw(cell, SliderData(value=value, hovered=hovered, dragging=dragging), cell.fs // 2)
        if commit and used:
            commit(*used)
        return value

    def knob(self, cell_or_pair, label, value):
        cell, commit = self._resolve(cell_or_pair)
        cx = int(cell.x + cell.width  // 2)
        cy = int(cell.y + cell.height // 2)
        r  = int(min(cell.width, cell.height) // 2 - 2)
        mx, my = rl.get_mouse_x(), rl.get_mouse_y()
        dragging = label in self._knob_drag
        if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
            if rl.check_collision_point_circle(rl.Vector2(mx, my), rl.Vector2(cx, cy), r + 4):
                self._knob_drag[label] = (my, value)
                dragging = True
        if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT) and dragging:
            del self._knob_drag[label]
            dragging = False
        if dragging:
            start_y, start_val = self._knob_drag[label]
            value = max(0.0, min(1.0, start_val + (start_y - my) / 120.0))
        draw = self._knob_hooks.get(label, default_knob_draw)
        used = draw(cell, KnobData(label=label, value=value, dragging=dragging), cell.fs // 2)
        if commit and used:
            commit(*used)
        return value

    def toggle(self, cell_or_pair, label):
        cell, commit = self._resolve(cell_or_pair)
        mx, my = rl.get_mouse_x(), rl.get_mouse_y()
        hovered = rl.check_collision_point_rec(rl.Vector2(mx, my), cell_rect(cell))
        if hovered and rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
            self._toggle_state[label] = not self._toggle_state.get(label, False)
        active = self._toggle_state.get(label, False)
        draw = self._toggle_hooks.get(label, default_toggle_draw)
        used = draw(cell, ToggleData(label=label, active=active, hovered=hovered), cell.fs // 2)
        if commit and used:
            commit(*used)
        return active

# ── helpers ───────────────────────────────────────────────────────────────────

def draw_rect(cell, color, label=""):
    rl.draw_rectangle_rec(cell_rect(cell), color)
    if label:
        tw = rl.measure_text(label, cell.fs)
        rl.draw_text(label,
            int(cell.x + (cell.width  - tw) // 2),
            int(cell.y + (cell.height - cell.fs) // 2),
            cell.fs, rl.WHITE)

def draw_label(cell, text):
    rl.draw_text(text,
        int(cell.x + PAD),
        int(cell.y + (cell.height - cell.fs) // 2),
        cell.fs, rl.BLACK)

def draw_drag_point(px, py, r, dragging):
    rl.draw_circle(px, py, r, rl.RED if dragging else rl.Color(200, 60, 60, 255))
    rl.draw_circle_lines(px, py, r, rl.BLACK)

# ── custom draw example: compact button, only 2 quants tall ──────────────────

def compact_button_draw(cell, data, q):
    # draw only top half of the cell, report 2 quants high
    half = Cell(cell.x, cell.y, cell.width, cell.height // 2, cell.fs - 4)
    bg = rl.Color(255, 180, 80, 255) if data.hovered else rl.Color(255, 210, 120, 255)
    rl.draw_rectangle_rec(cell_rect(half), bg)
    rl.draw_rectangle_lines_ex(cell_rect(half), 1, rl.Color(180, 100, 0, 255))
    tw = rl.measure_text(data.label, half.fs)
    rl.draw_text(data.label,
        int(half.x + (half.width - tw) // 2),
        int(half.y + (half.height - half.fs) // 2),
        half.fs, rl.BLACK)
    w = (cell.width + PAD * 2) // q
    return (w, 2)   # only 2 quants tall consumed

# ── demo ──────────────────────────────────────────────────────────────────────

def main():
    rl.init_window(SCREEN_W, SCREEN_H, "Grid Layout Demo")
    rl.set_target_fps(60)

    drag_x   = 480
    drag_y   = 36
    drag_r   = 12
    dragging = False
    COLS     = 24
    clicked  = ["none"]

    knob_val = [0.5, 0.3, 0.8]
    gain     = [0.5]

    g  = Grid()
    ui = Widgets()

    # register compact draw for "Compact" button
    ui.set_button_draw("Compact", compact_button_draw)

    while not rl.window_should_close():
        mx, my = rl.get_mouse_x(), rl.get_mouse_y()
        mv = rl.Vector2(mx, my)

        if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
            if rl.check_collision_point_circle(mv, rl.Vector2(drag_x, drag_y), drag_r + 4):
                dragging = True
        if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT):
            dragging = False
        if dragging:
            drag_x = max(200, min(mx, SCREEN_W - 300))

        quant = max(8, drag_x // COLS)

        rl.begin_drawing()
        rl.clear_background(rl.Color(245, 245, 245, 255))

        rl.draw_line(drag_x, 0, drag_x, SCREEN_H, rl.Color(180, 180, 220, 255))
        draw_drag_point(drag_x, drag_y, drag_r, dragging)
        rl.draw_text(f"quant={quant}px  fs={quant*2}px  drag red dot to reflow", 20, 14, 20, rl.DARKGRAY)

        g.setup(20, 80, quant, drag_x / SCREEN_W)

        ui.button(g.get(8, 4), "Alpha",    clicked)
        ui.button(g.get(8, 4), "Beta",     clicked)
        ui.button(g.get(8, 4), "Gamma",    clicked)
        ui.button(g.getrow(4), "Full Row", clicked)

        draw_label(g.get(10, 3), "Status: OK")
        draw_rect(g.get(6,   3), rl.Color(60,  180, 80,  255), "GREEN")
        draw_rect(g.getrow(3),   rl.Color(220, 140, 40,  255), "REST")

        g.movetofreerow()
        ui.button(g.get(12, 4), "Wide",    clicked)
        draw_rect(g.get(6,  8), rl.Color(60,  120, 220, 255), "Tall")
        draw_rect(g.getrow(4),  rl.Color(180, 100, 200, 255), "fill")

        g.movetofreerow()
        ui.button(g.place("Auto A"),       "Auto A",       clicked)
        ui.button(g.place("Auto B"),       "Auto B",       clicked)
        ui.button(g.place("Longer Label"), "Longer Label", clicked)
        ui.button(g.place("X"),            "X",            clicked)

        g.movetofreerow()
        knob_val[0] = ui.knob(g.place_fixed(3, 3), "Vol",    knob_val[0])
        knob_val[1] = ui.knob(g.place_fixed(3, 3), "Pan",    knob_val[1])
        knob_val[2] = ui.knob(g.place_fixed(3, 3), "Reverb", knob_val[2])

        g.movetofreerow()
        gain[0] = ui.slider(g.getrow(3), "Gain", gain[0])

        g.movetofreerow()
        # dynamic: budget 8×4, draw fn reports it only used 2 tall
        ui.button(g.getdyn(8, 4), "Compact", clicked)
        ui.button(g.get(8, 4),    "Normal",  clicked)

        g.movetofreerow()
        ui.button(g.getrow(4), "After Knobs", clicked)

        ur_x, ur_y = g.upper_right()
        g.setup(ur_x + quant, ur_y, 16, 1.0)

        draw_label(g.get(g.cols // 3, 2), "Child Grid")
        draw_rect(g.get(12, 5), rl.Color(180, 100, 200, 255), "more")
        g.movetofreerow()
        ui.button(g.place("Child A"), "Child A", clicked)
        ui.button(g.place("Child B"), "Child B", clicked)
        draw_rect(g.get(g.cols // 2, 4), rl.Color(100, 200, 200, 255), "Teal")
        ui.button(g.getrow(4), "Child C", clicked)
        draw_label(g.getrow(3), "fixed-size text here")

        rl.draw_text(
            f"Clicked: {clicked[0]}  |  Vol:{knob_val[0]:.2f} Pan:{knob_val[1]:.2f} "
            f"Rev:{knob_val[2]:.2f}  Gain:{gain[0]:.2f}",
            20, SCREEN_H - 40, 24, rl.DARKBLUE)

        rl.end_drawing()

    rl.close_window()

main()
