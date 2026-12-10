## README — Quant Grid UI

### Concept

Everything is sized in **quants**. One quant = half a font row height. Font size = `quant × 2`. You never touch pixels directly.

```
quant = font_size / 2
cell(w=8, h=4) → 8q wide, 4q tall → 128×64 px at quant=16
```

Grid tracks a cursor and an occupied-cell set. You call `get` or `getrow`, get a `Cell` back, pass it to a draw function. That's it.

---

### Layout Model

Layouts are fundamental. **Absolute positioning is disabled** — all positioning is relative to the grid.

Layout bounds cascade: the first grid is constrained by screen size; every inner grid is constrained by its parent. 
Overlaying is allowed — a grid can be placed as an overlay with explicit draw priority.

```python
g2 = Grid.AddNewAsOverlay(priority=10)
```

---

### Font Size

Font size is a fundamental property of the grid, not a per-element setting.

A **font definition** contains:
- Font loading info
- A set of valid discrete sizes (e.g. `18, 24, 32`)

You set font size by target line count — the grid picks the largest valid size that fits:

```python
g.SetFontSizeFromLines(n_lines)          # fit n lines into grid height
g.SetFontSizeFromNearestLines(n_lines)   # pick nearest valid size from font def
```

Example: font def has sizes `[18, 24, 32]`, grid height fits 123 lines → picks smallest valid size that satisfies the constraint.

Quant derives from font size:
```
quant = font_size / 2
```

---

### Setup

```python
g = Grid()
g.setup(ox, oy, quant, cols)
```

| arg | type | meaning |
|---|---|---|
| `ox`, `oy` | int or float | origin px, or fraction of screen (`0.5` = half screen) |
| `quant` | int | px per quant |
| `cols` | int or float | column count, or fraction of remaining width (`1.0` = all of it) |

```python
g.setup(20, 80, 16, 24)          # 20px from left, 24 cols
g.setup(0.0, 0.0, 16, 0.7)       # left edge, 70% of screen width
g.setup(ur_x, 80, 16, 1.0)       # from ur_x to right edge
```

---

### Cursor calls

```python
cell = g.get(w, h)        # reserve w×h quants at cursor, advance
cell = g.getrow(h)        # reserve rest of current row, h tall
cell = g.place(label, h)  # auto-width from text length, h=4 default
cell = g.place_fixed(w,h) # fixed size, no label
g.movetofreerow()         # skip cursor to next fully free row
ur_x, ur_y = g.upper_right()  # pixel coords of grid's top-right corner
```

Cursor advances right, wraps to next row when full. Tall elements (`get(w, 8)`) mark multiple rows occupied — `movetofreerow()` skips past them cleanly.

---

### Draw functions

```python
draw_btn(cell, label, clicked_log)     # explicit cell
draw_btn(grid, label, clicked_log)     # implicit: grid.place(label) called internally

draw_label(cell, text)
draw_rect(cell, color, label="")

value = draw_knob(grid, label, value)  # default 3×3 quants, drag up/down
```

`clicked_log` is a `list[str]` — last clicked label stored at index 0.

---

### Knob

```python
knob_val = 0.5
knob_val = draw_knob(g, "Vol", knob_val)
```

- Fixed 3×3 quants, no size arg
- Drag up → increase, drag down → decrease
- 120 px drag = full 0→1 sweep
- Returns new value each frame

---

### Adding a new default-sized element

```python
def draw_mywidget(grid, ...):
    c = grid.place_fixed(W_QUANTS, H_QUANTS)   # declare your size here
    # draw using c.x, c.y, c.width, c.height, c.fs
```

Element owns its quant footprint. Grid just places it.

---

### Child grids

```python
ur_x, ur_y = g.upper_right()
g.setup(ur_x + gap, ur_y, fixed_quant, 1.0)   # reuse same Grid object
# draw into it normally
```

`setup()` resets cursor and occupied set — safe to reuse one `Grid` instance per frame.