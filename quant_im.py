import pyray as rl
import imgui
from imgui.integrations.opengl import ProgrammablePipelineRenderer
import math
from collections import namedtuple

SCREEN_W = 1920
SCREEN_H = 1080
PAD = 3

Cell = namedtuple("Cell", ["x", "y", "width", "height", "fs"])

def cell_rect(c):
    return rl.Rectangle(c.x, c.y, c.width, c.height)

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

    def getdyn(self, max_w, max_h):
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


# --- font setup ---
# Pre-load sizes 8..80 step 2 into atlas before renderer init.
# Returns dict: int size -> ImFont*
FONT_PATH = "C:/Windows/Fonts/arialbd.ttf"
FONT_SIZES = list(range(8, 82, 2))

def build_font_atlas(io):
    fonts = {}
    for sz in FONT_SIZES:
        f = io.fonts.add_font_from_file_ttf(FONT_PATH, sz)
        fonts[sz] = f
    return fonts

def nearest_font(fonts, fs):
    fs = max(8, min(fs, 80))
    # snap to even
    snapped = int(round(fs / 2.0)) * 2
    snapped = max(8, min(snapped, 80))
    return fonts[snapped]


# --- cell helpers ---

_uid_counter = [0]

def _uid():
    _uid_counter[0] += 1
    return _uid_counter[0]

def _begin_cell(cell, uid):
    imgui.set_next_window_position(cell.x, cell.y)
    imgui.set_next_window_size(cell.width, cell.height)
    flags = (imgui.WINDOW_NO_TITLE_BAR | imgui.WINDOW_NO_RESIZE |
             imgui.WINDOW_NO_MOVE | imgui.WINDOW_NO_SCROLLBAR |
             imgui.WINDOW_NO_SCROLL_WITH_MOUSE | imgui.WINDOW_NO_BACKGROUND |
             imgui.WINDOW_NO_SAVED_SETTINGS)
    imgui.push_style_var(imgui.STYLE_WINDOW_PADDING, (2, 2))
    imgui.begin(f"##cell_{uid}", flags=flags)

def _end_cell():
    imgui.end()
    imgui.pop_style_var()


def im_button(cell, label):
    uid = _uid()
    _begin_cell(cell, uid)
    clicked = imgui.button(f"{label}##{uid}", width=cell.width - 4, height=cell.height - 4)
    _end_cell()
    return clicked


def im_label(cell, text):
    uid = _uid()
    _begin_cell(cell, uid)
    imgui.text(text)
    _end_cell()


def im_slider(cell, label, value, lo=0.0, hi=1.0):
    uid = _uid()
    _begin_cell(cell, uid)
    imgui.set_next_item_width(cell.width - 4)
    changed, new_val = imgui.slider_float(f"##{label}_{uid}", value, lo, hi,
                                          format=f"{label}: %.2f")
    _end_cell()
    return new_val if changed else value


def im_toggle(cell, label, active):
    uid = _uid()
    _begin_cell(cell, uid)
    _changed, new_val = imgui.checkbox(f"{label}##{uid}", active)
    _end_cell()
    return new_val


def im_dropdown(cell, label_id, options, selected):
    uid = _uid()
    _begin_cell(cell, uid)
    imgui.set_next_item_width(cell.width - 4)
    changed, new_sel = imgui.combo(f"##{label_id}_{uid}", selected, options)
    _end_cell()
    return new_sel if changed else selected


def im_color_rect(cell, color, label=""):
    r = color.r / 255.0
    g = color.g / 255.0
    b = color.b / 255.0
    a = color.a / 255.0
    dl = imgui.get_background_draw_list()
    dl.add_rect_filled(cell.x, cell.y,
                       cell.x + cell.width, cell.y + cell.height,
                       imgui.get_color_u32_rgba(r, g, b, a))
    if label:
        uid = _uid()
        _begin_cell(cell, uid)
        tw = imgui.calc_text_size(label)[0]
        th = imgui.get_text_line_height()
        imgui.set_cursor_pos(((cell.width - tw) / 2, (cell.height - th) / 2))
        imgui.text_colored(label, 1.0, 1.0, 1.0, 1.0)
        _end_cell()


_knob_drag = {}

def im_knob(cell, label, value):
    cx = int(cell.x + cell.width  // 2)
    cy = int(cell.y + cell.height // 2)
    r  = int(min(cell.width, cell.height) // 2 - 4)
    mp = rl.get_mouse_position()
    mx, my = int(mp.x), int(mp.y)

    dragging = label in _knob_drag
    if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
        if rl.check_collision_point_circle(rl.Vector2(mx, my), rl.Vector2(cx, cy), r + 4):
            _knob_drag[label] = (my, value)
            dragging = True
    if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT) and dragging:
        del _knob_drag[label]
        dragging = False
    if dragging:
        start_y, start_val = _knob_drag[label]
        value = max(0.0, min(1.0, start_val + (start_y - my) / 120.0))

    dl = imgui.get_background_draw_list()
    fill = (imgui.get_color_u32_rgba(0.24, 0.24, 0.31, 1.0)
            if not dragging else
            imgui.get_color_u32_rgba(0.31, 0.31, 0.47, 1.0))
    dl.add_circle_filled(cx, cy, r, fill, 32)
    dl.add_circle(cx, cy, r, imgui.get_color_u32_rgba(0.7, 0.7, 0.78, 1.0), 32)

    angle = math.pi * 0.75 + value * math.pi * 1.5
    ix = int(cx + math.cos(angle) * (r - 3))
    iy = int(cy + math.sin(angle) * (r - 3))
    dl.add_line(cx, cy, ix, iy,
                imgui.get_color_u32_rgba(1.0, 0.86, 0.31, 1.0), 2.0)

    uid = _uid()
    _begin_cell(cell, uid)
    tw = imgui.calc_text_size(label)[0]
    th = imgui.get_text_line_height()
    imgui.set_cursor_pos(((cell.width - tw) / 2, cell.height - th - 2))
    imgui.text_colored(label, 0.4, 0.4, 0.4, 1.0)
    _end_cell()
    return value


def draw_drag_point(px, py, r, dragging):
    rl.draw_circle(px, py, r, rl.RED if dragging else rl.Color(200, 60, 60, 255))
    rl.draw_circle_lines(px, py, r, rl.BLACK)


def main():
    rl.init_window(SCREEN_W, SCREEN_H, "Grid + ImGui Demo")
    rl.set_target_fps(60)

    imgui.create_context()
    io = imgui.get_io()
    io.display_size = (rl.get_render_width(), rl.get_render_height())

    # build full atlas before renderer init
    fonts = build_font_atlas(io)

    # renderer init uploads atlas to GPU here
    renderer = ProgrammablePipelineRenderer()

    drag_x   = 480
    drag_y   = 36
    drag_r   = 12
    dragging = False
    COLS     = 24

    clicked_label = ["none"]
    knob_val  = [0.5, 0.3, 0.8]
    gain      = [0.5]
    tog_a     = [False]
    tog_b     = [True]
    waveform  = [0]

    WAVE_OPTIONS = ["Sine", "Square", "Saw", "Triangle"]
    g = Grid()

    while not rl.window_should_close():
        mp = rl.get_mouse_position()
        mx, my = int(mp.x), int(mp.y)
        mv = rl.Vector2(mx, my)

        if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
            if rl.check_collision_point_circle(mv, rl.Vector2(drag_x, drag_y), drag_r + 4):
                dragging = True
        if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT):
            dragging = False
        if dragging:
            drag_x = max(200, min(mx, SCREEN_W - 300))

        quant = max(8, drag_x // COLS)
        fs    = max(10, quant)

        io.delta_time   = max(rl.get_frame_time(), 0.0001)
        io.display_size = (rl.get_render_width(), rl.get_render_height())
        io.mouse_pos    = (mx, my)
        io.mouse_down[0] = rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT)
        io.mouse_down[1] = rl.is_mouse_button_down(rl.MOUSE_BUTTON_RIGHT)
        wheel = rl.get_mouse_wheel_move()
        if wheel != 0:
            io.mouse_wheel = wheel

        imgui.new_frame()
        _uid_counter[0] = 0

        # push font sized to current quant for entire frame
        imgui.push_font(nearest_font(fonts, fs))

        rl.begin_drawing()
        rl.clear_background(rl.Color(245, 245, 245, 255))

        rl.draw_line(drag_x, 0, drag_x, SCREEN_H, rl.Color(180, 180, 220, 255))
        draw_drag_point(drag_x, drag_y, drag_r, dragging)
        rl.draw_text(f"quant={quant}px  fs={fs}px  drag red dot to reflow",
                     20, 14, 20, rl.DARKGRAY)

        g.setup(20, 80, quant, drag_x / SCREEN_W)

        if im_button(g.get(8, 4), "Alpha"):    clicked_label[0] = "Alpha"
        if im_button(g.get(8, 4), "Beta"):     clicked_label[0] = "Beta"
        if im_button(g.get(8, 4), "Gamma"):    clicked_label[0] = "Gamma"
        if im_button(g.getrow(4), "Full Row"): clicked_label[0] = "Full Row"

        im_label(g.get(10, 3), "Status: OK")
        im_color_rect(g.get(6,  3), rl.Color(60,  180, 80,  255), "GREEN")
        im_color_rect(g.getrow(3), rl.Color(220, 140, 40,  255), "REST")

        g.movetofreerow()
        if im_button(g.get(12, 4), "Wide"):    clicked_label[0] = "Wide"
        im_color_rect(g.get(6,  8), rl.Color(60,  120, 220, 255), "Tall")
        im_color_rect(g.getrow(4), rl.Color(180, 100, 200, 255), "fill")

        g.movetofreerow()
        if im_button(g.place("Auto A"),       "Auto A"):       clicked_label[0] = "Auto A"
        if im_button(g.place("Auto B"),       "Auto B"):       clicked_label[0] = "Auto B"
        if im_button(g.place("Longer Label"), "Longer Label"): clicked_label[0] = "Longer Label"
        if im_button(g.place("X"),            "X"):            clicked_label[0] = "X"

        g.movetofreerow()
        knob_val[0] = im_knob(g.place_fixed(4, 4), "Vol",    knob_val[0])
        knob_val[1] = im_knob(g.place_fixed(4, 4), "Pan",    knob_val[1])
        knob_val[2] = im_knob(g.place_fixed(4, 4), "Reverb", knob_val[2])

        g.movetofreerow()
        gain[0] = im_slider(g.getrow(3), "Gain", gain[0])

        g.movetofreerow()
        tog_a[0] = im_toggle(g.get(8, 4), "Toggle A", tog_a[0])
        tog_b[0] = im_toggle(g.get(8, 4), "Toggle B", tog_b[0])

        cell, commit = g.getdyn(10, 8)
        waveform[0] = im_dropdown(cell, "waveform", WAVE_OPTIONS, waveform[0])
        commit(10, 4)

        g.movetofreerow()
        cell, commit = g.getdyn(8, 4)
        if im_button(cell, "Compact"):
            clicked_label[0] = "Compact"
        commit(8, 2)

        if im_button(g.get(8, 4), "Normal"): clicked_label[0] = "Normal"

        g.movetofreerow()
        if im_button(g.getrow(4), "After Knobs"): clicked_label[0] = "After Knobs"

        ur_x, ur_y = g.upper_right()
        g.setup(ur_x + quant, ur_y, 16, 1.0)

        im_label(g.get(g.cols // 3, 2), "Child Grid")
        im_color_rect(g.get(12, 5), rl.Color(180, 100, 200, 255), "more")
        g.movetofreerow()
        if im_button(g.place("Child A"), "Child A"): clicked_label[0] = "Child A"
        if im_button(g.place("Child B"), "Child B"): clicked_label[0] = "Child B"
        im_color_rect(g.get(g.cols // 2, 4), rl.Color(100, 200, 200, 255), "Teal")
        if im_button(g.getrow(4), "Child C"): clicked_label[0] = "Child C"
        im_label(g.getrow(3), "fixed-size text here")

        rl.draw_text(
            f"Clicked: {clicked_label[0]}  |  "
            f"Vol:{knob_val[0]:.2f} Pan:{knob_val[1]:.2f} Rev:{knob_val[2]:.2f}  "
            f"Gain:{gain[0]:.2f}  TogA:{tog_a[0]}  TogB:{tog_b[0]}  "
            f"Wave:{WAVE_OPTIONS[waveform[0]]}",
            20, SCREEN_H - 40, 24, rl.DARKBLUE)

        imgui.pop_font()
        imgui.render()
        renderer.render(imgui.get_draw_data())

        rl.end_drawing()

    renderer.shutdown()
    imgui.destroy_context()
    rl.close_window()

main()
