#!/usr/bin/env python3
"""
Layover App - Floating arcade game overlay for Mac
Toggle with Cmd+G | Games pause when hidden | Progress saved
"""

import tkinter as tk
from tkinter import ttk
import json, os, time, random, threading
from pynput import keyboard

SAVE_FILE = os.path.expanduser("~/.layover_progress.json")
HOTKEY = "<cmd>+g"

# ─── Progress persistence ────────────────────────────────────────────────────

def load_progress():
    try:
        with open(SAVE_FILE) as f:
            return json.load(f)
    except:
        return {"snake": {"high_score": 0}, "tetris": {"high_score": 0}, "breakout": {"high_score": 0}}

def save_progress(data):
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ─── Snake Game ──────────────────────────────────────────────────────────────

class SnakeGame(tk.Frame):
    W, H, SZ = 300, 300, 15

    def __init__(self, parent, progress, on_save):
        super().__init__(parent, bg="#0f172a")
        self.progress = progress
        self.on_save = on_save
        self.paused = False
        self._after_id = None
        self.canvas = tk.Canvas(self, width=self.W, height=self.H, bg="#0f172a", highlightthickness=0)
        self.canvas.pack()
        self._build_hud()
        self.reset()
        self.bind_keys()

    def _build_hud(self):
        hud = tk.Frame(self, bg="#0f172a")
        hud.pack(fill="x", padx=8, pady=4)
        self.score_var = tk.StringVar(value="Score: 0")
        self.hi_var = tk.StringVar(value=f"Best: {self.progress['snake']['high_score']}")
        tk.Label(hud, textvariable=self.score_var, bg="#0f172a", fg="#34d399", font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(hud, textvariable=self.hi_var, bg="#0f172a", fg="#64748b", font=("Helvetica", 11)).pack(side="right")

    def reset(self):
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.dir = (1, 0)
        self.next_dir = (1, 0)
        self.score = 0
        self.score_var.set("Score: 0")
        self.running = True
        self.place_food()
        self.tick()

    def place_food(self):
        cols, rows = self.W // self.SZ, self.H // self.SZ
        while True:
            f = (random.randint(0, cols-1), random.randint(0, rows-1))
            if f not in self.snake:
                self.food = f
                break

    def bind_keys(self):
        for w in (self, self.canvas):
            w.bind("<Up>",    lambda e: self._set_dir(0,-1))
            w.bind("<Down>",  lambda e: self._set_dir(0, 1))
            w.bind("<Left>",  lambda e: self._set_dir(-1,0))
            w.bind("<Right>", lambda e: self._set_dir(1, 0))
            w.bind("<r>",     lambda e: self.reset())

    def _set_dir(self, dx, dy):
        if (dx, dy) != (-self.dir[0], -self.dir[1]):
            self.next_dir = (dx, dy)

    def tick(self):
        if self.paused or not self.running:
            return
        self.dir = self.next_dir
        hx, hy = self.snake[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]
        cols, rows = self.W // self.SZ, self.H // self.SZ
        if nx < 0 or ny < 0 or nx >= cols or ny >= rows or (nx, ny) in self.snake:
            self.game_over()
            return
        self.snake.insert(0, (nx, ny))
        if (nx, ny) == self.food:
            self.score += 10
            self.score_var.set(f"Score: {self.score}")
            if self.score > self.progress["snake"]["high_score"]:
                self.progress["snake"]["high_score"] = self.score
                self.hi_var.set(f"Best: {self.score}")
                self.on_save()
            self.place_food()
        else:
            self.snake.pop()
        self.draw()
        self._after_id = self.after(120, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("all")
        # grid
        for x in range(0, self.W, self.SZ):
            c.create_line(x, 0, x, self.H, fill="#1e293b")
        for y in range(0, self.H, self.SZ):
            c.create_line(0, y, self.W, y, fill="#1e293b")
        # food
        fx, fy = self.food
        c.create_oval(fx*self.SZ+2, fy*self.SZ+2, (fx+1)*self.SZ-2, (fy+1)*self.SZ-2, fill="#f43f5e", outline="")
        # snake
        for i, (sx, sy) in enumerate(self.snake):
            color = "#34d399" if i == 0 else "#059669"
            c.create_rectangle(sx*self.SZ+1, sy*self.SZ+1, (sx+1)*self.SZ-1, (sy+1)*self.SZ-1, fill=color, outline="")

    def game_over(self):
        self.running = False
        self.canvas.create_text(self.W//2, self.H//2, text=f"Game Over!\nScore: {self.score}\nPress R to restart",
                                fill="white", font=("Helvetica", 16, "bold"), justify="center")

    def pause(self):
        self.paused = True
        if self._after_id:
            self.after_cancel(self._after_id)

    def resume(self):
        if self.paused and self.running:
            self.paused = False
            self.tick()


# ─── Breakout Game ───────────────────────────────────────────────────────────

class BreakoutGame(tk.Frame):
    W, H = 300, 320

    def __init__(self, parent, progress, on_save):
        super().__init__(parent, bg="#0f172a")
        self.progress = progress
        self.on_save = on_save
        self.paused = False
        self._after_id = None
        self.canvas = tk.Canvas(self, width=self.W, height=self.H, bg="#0f172a", highlightthickness=0)
        self.canvas.pack()
        self._build_hud()
        self.canvas.bind("<Motion>", self.mouse_move)
        self.reset()

    def _build_hud(self):
        hud = tk.Frame(self, bg="#0f172a")
        hud.pack(fill="x", padx=8, pady=4)
        self.score_var = tk.StringVar(value="Score: 0")
        self.hi_var = tk.StringVar(value=f"Best: {self.progress['breakout']['high_score']}")
        tk.Label(hud, textvariable=self.score_var, bg="#0f172a", fg="#f59e0b", font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(hud, textvariable=self.hi_var, bg="#0f172a", fg="#64748b", font=("Helvetica", 11)).pack(side="right")

    def reset(self):
        self.score = 0
        self.score_var.set("Score: 0")
        self.px, self.pw, self.ph = self.W//2, 60, 10
        self.py = self.H - 30
        self.bx, self.by = self.W//2, self.H//2
        self.bdx, self.bdy = 3, -3
        self.br = 7
        self.running = True
        self.lives = 3
        self._make_bricks()
        self.tick()

    def _make_bricks(self):
        colors = ["#f43f5e","#f97316","#eab308","#22c55e","#3b82f6","#8b5cf6"]
        self.bricks = []
        rows, cols = 5, 8
        bw = (self.W - 20) // cols
        bh = 18
        for r in range(rows):
            for c in range(cols):
                x = 10 + c * bw
                y = 40 + r * (bh + 4)
                self.bricks.append([x, y, x+bw-4, y+bh, colors[r % len(colors)], True])

    def mouse_move(self, e):
        self.px = max(self.pw//2, min(self.W - self.pw//2, e.x))

    def tick(self):
        if self.paused or not self.running:
            return
        # move ball
        self.bx += self.bdx
        self.by += self.bdy
        # walls
        if self.bx - self.br <= 0 or self.bx + self.br >= self.W:
            self.bdx *= -1
        if self.by - self.br <= 0:
            self.bdy *= -1
        # paddle
        if (self.by + self.br >= self.py and
                self.px - self.pw//2 <= self.bx <= self.px + self.pw//2):
            offset = (self.bx - self.px) / (self.pw // 2)
            self.bdx = offset * 4
            self.bdy = -abs(self.bdy)
        # bottom
        if self.by + self.br >= self.H:
            self.lives -= 1
            if self.lives <= 0:
                self.game_over()
                return
            self.bx, self.by = self.W//2, self.H//2
            self.bdy = -3
        # bricks
        for b in self.bricks:
            if not b[5]: continue
            if b[0] <= self.bx <= b[2] and b[1] <= self.by <= b[3]:
                b[5] = False
                self.bdy *= -1
                self.score += 5
                self.score_var.set(f"Score: {self.score}")
                if self.score > self.progress["breakout"]["high_score"]:
                    self.progress["breakout"]["high_score"] = self.score
                    self.hi_var.set(f"Best: {self.score}")
                    self.on_save()
        if all(not b[5] for b in self.bricks):
            self._make_bricks()
            self.score += 50
        self.draw()
        self._after_id = self.after(16, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("all")
        for b in self.bricks:
            if b[5]:
                c.create_rectangle(b[0], b[1], b[2], b[3], fill=b[4], outline="")
        # paddle
        c.create_rectangle(self.px - self.pw//2, self.py, self.px + self.pw//2, self.py + self.ph,
                           fill="#60a5fa", outline="")
        # ball
        c.create_oval(self.bx-self.br, self.by-self.br, self.bx+self.br, self.by+self.br,
                      fill="white", outline="")
        # lives
        for i in range(self.lives):
            c.create_oval(8+i*16, 8, 20+i*16, 20, fill="#f43f5e", outline="")

    def game_over(self):
        self.running = False
        self.canvas.create_text(self.W//2, self.H//2,
                                text=f"Game Over!\nScore: {self.score}\nPress R to restart",
                                fill="white", font=("Helvetica", 14, "bold"), justify="center", tags="go")
        self.canvas.bind("<r>", lambda e: self.reset())

    def pause(self):
        self.paused = True
        if self._after_id:
            self.after_cancel(self._after_id)

    def resume(self):
        if self.paused and self.running:
            self.paused = False
            self.tick()


# ─── Tetris Game ─────────────────────────────────────────────────────────────

class TetrisGame(tk.Frame):
    COLS, ROWS, SZ = 10, 20, 15
    SHAPES = [
        [[1,1,1,1]],
        [[1,1],[1,1]],
        [[1,1,1],[0,1,0]],
        [[1,1,1],[1,0,0]],
        [[1,1,1],[0,0,1]],
        [[1,1,0],[0,1,1]],
        [[0,1,1],[1,1,0]],
    ]
    COLORS = ["#06b6d4","#eab308","#a855f7","#f97316","#3b82f6","#f43f5e","#22c55e"]

    def __init__(self, parent, progress, on_save):
        super().__init__(parent, bg="#0f172a")
        self.progress = progress
        self.on_save = on_save
        self.paused = False
        self._after_id = None
        w = self.COLS * self.SZ
        h = self.ROWS * self.SZ
        self.canvas = tk.Canvas(self, width=w, height=h, bg="#0f172a", highlightthickness=0)
        self.canvas.pack()
        self._build_hud()
        self.bind_keys()
        self.reset()

    def _build_hud(self):
        hud = tk.Frame(self, bg="#0f172a")
        hud.pack(fill="x", padx=8, pady=4)
        self.score_var = tk.StringVar(value="Score: 0")
        self.hi_var = tk.StringVar(value=f"Best: {self.progress['tetris']['high_score']}")
        tk.Label(hud, textvariable=self.score_var, bg="#0f172a", fg="#a855f7", font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(hud, textvariable=self.hi_var, bg="#0f172a", fg="#64748b", font=("Helvetica", 11)).pack(side="right")

    def reset(self):
        self.board = [[None]*self.COLS for _ in range(self.ROWS)]
        self.score = 0
        self.score_var.set("Score: 0")
        self.running = True
        self.new_piece()
        self.tick()

    def new_piece(self):
        idx = random.randint(0, len(self.SHAPES)-1)
        self.shape = self.SHAPES[idx]
        self.color = self.COLORS[idx]
        self.px = self.COLS//2 - len(self.shape[0])//2
        self.py = 0
        if not self.valid(self.shape, self.px, self.py):
            self.game_over()

    def valid(self, shape, px, py):
        for r, row in enumerate(shape):
            for c, cell in enumerate(row):
                if cell:
                    nr, nc = py+r, px+c
                    if nc < 0 or nc >= self.COLS or nr >= self.ROWS:
                        return False
                    if nr >= 0 and self.board[nr][nc]:
                        return False
        return True

    def rotate(self, shape):
        return [list(row) for row in zip(*shape[::-1])]

    def bind_keys(self):
        for w in (self, self.canvas):
            w.bind("<Left>",  lambda e: self.move(-1, 0))
            w.bind("<Right>", lambda e: self.move(1, 0))
            w.bind("<Down>",  lambda e: self.move(0, 1))
            w.bind("<Up>",    lambda e: self.do_rotate())
            w.bind("<space>", lambda e: self.hard_drop())
            w.bind("<r>",     lambda e: self.reset())

    def move(self, dx, dy):
        if self.valid(self.shape, self.px+dx, self.py+dy):
            self.px += dx; self.py += dy

    def do_rotate(self):
        r = self.rotate(self.shape)
        if self.valid(r, self.px, self.py):
            self.shape = r

    def hard_drop(self):
        while self.valid(self.shape, self.px, self.py+1):
            self.py += 1
        self.lock()

    def lock(self):
        for r, row in enumerate(self.shape):
            for c, cell in enumerate(row):
                if cell and self.py+r >= 0:
                    self.board[self.py+r][self.px+c] = self.color
        cleared = 0
        new_board = [row for row in self.board if any(cell is None for cell in row)]
        cleared = self.ROWS - len(new_board)
        self.board = [[None]*self.COLS for _ in range(cleared)] + new_board
        pts = [0, 100, 300, 500, 800][cleared]
        self.score += pts
        self.score_var.set(f"Score: {self.score}")
        if self.score > self.progress["tetris"]["high_score"]:
            self.progress["tetris"]["high_score"] = self.score
            self.hi_var.set(f"Best: {self.score}")
            self.on_save()
        self.new_piece()

    def tick(self):
        if self.paused or not self.running:
            return
        if self.valid(self.shape, self.px, self.py+1):
            self.py += 1
        else:
            self.lock()
        self.draw()
        speed = max(100, 500 - self.score // 10)
        self._after_id = self.after(speed, self.tick)

    def draw(self):
        c = self.canvas
        c.delete("all")
        S = self.SZ
        for r in range(self.ROWS):
            for col in range(self.COLS):
                x, y = col*S, r*S
                cell = self.board[r][col]
                c.create_rectangle(x+1, y+1, x+S-1, y+S-1, fill=cell if cell else "#1e293b", outline="")
        for r, row in enumerate(self.shape):
            for col, cell in enumerate(row):
                if cell:
                    x = (self.px+col)*S
                    y = (self.py+r)*S
                    c.create_rectangle(x+1, y+1, x+S-1, y+S-1, fill=self.color, outline="")

    def game_over(self):
        self.running = False
        self.canvas.create_text(self.COLS*self.SZ//2, self.ROWS*self.SZ//2,
                                text=f"Game Over!\nScore: {self.score}\nPress R to restart",
                                fill="white", font=("Helvetica", 14, "bold"), justify="center")

    def pause(self):
        self.paused = True
        if self._after_id:
            self.after_cancel(self._after_id)

    def resume(self):
        if self.paused and self.running:
            self.paused = False
            self.tick()


# ─── Main App ────────────────────────────────────────────────────────────────

class LayoverApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Layover")
        self.root.configure(bg="#0f172a")
        self.root.resizable(False, False)

        # Floating: always on top
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.97)

        # Remove from dock / taskbar on Mac
        try:
            self.root.tk.call("::tk::unsupported::MacWindowStyle", "style", self.root._w, "floating", "none")
        except:
            pass

        self.visible = True
        self.progress = load_progress()

        self._build_ui()
        self._setup_hotkey()

        # Center window
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        self.root.geometry(f"+{sw//2 - w//2}+{sh//2 - h//2}")

        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.mainloop()

    def _build_ui(self):
        # Title bar
        bar = tk.Frame(self.root, bg="#1e293b", pady=6)
        bar.pack(fill="x")
        tk.Label(bar, text="🎮 Layover", bg="#1e293b", fg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left", padx=12)
        tk.Label(bar, text="⌘G to hide", bg="#1e293b", fg="#64748b",
                 font=("Helvetica", 10)).pack(side="right", padx=8)
        btn_quit = tk.Button(bar, text="✕", bg="#1e293b", fg="#64748b",
                              bd=0, font=("Helvetica", 13), command=self.quit,
                              activebackground="#1e293b", activeforeground="white", cursor="hand2")
        btn_quit.pack(side="right")

        # Tabs
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background="#0f172a", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#94a3b8",
                        font=("Helvetica", 11, "bold"), padding=[12, 6])
        style.map("TNotebook.Tab", background=[("selected","#0f172a")], foreground=[("selected","white")])

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True)

        self.snake = SnakeGame(self.nb, self.progress, self.save)
        self.tetris = TetrisGame(self.nb, self.progress, self.save)
        self.breakout = BreakoutGame(self.nb, self.progress, self.save)

        self.nb.add(self.snake,   text="🐍 Snake")
        self.nb.add(self.tetris,  text="🧱 Tetris")
        self.nb.add(self.breakout,text="🏓 Breakout")

        self.nb.bind("<<NotebookTabChanged>>", self._tab_changed)

        # Hint bar
        hint = tk.Frame(self.root, bg="#0f172a", pady=4)
        hint.pack(fill="x")
        tk.Label(hint, text="Arrow keys to play · R to restart", bg="#0f172a",
                 fg="#475569", font=("Helvetica", 9)).pack()

    def _tab_changed(self, e):
        # Focus the canvas of the active game so keys work
        tab = self.nb.index(self.nb.select())
        games = [self.snake, self.tetris, self.breakout]
        games[tab].canvas.focus_set()

    def save(self):
        save_progress(self.progress)

    def _setup_hotkey(self):
        def on_activate():
            self.root.after(0, self.toggle)

        self.listener = keyboard.GlobalHotKeys({HOTKEY: on_activate})
        self.listener.start()

    def toggle(self):
        if self.visible:
            self._pause_active()
            self.root.withdraw()
            self.visible = False
        else:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.visible = True
            self._resume_active()
            tab = self.nb.index(self.nb.select())
            [self.snake, self.tetris, self.breakout][tab].canvas.focus_set()

    def _pause_active(self):
        for g in (self.snake, self.tetris, self.breakout):
            g.pause()

    def _resume_active(self):
        tab = self.nb.index(self.nb.select())
        [self.snake, self.tetris, self.breakout][tab].resume()

    def quit(self):
        self.save()
        self.listener.stop()
        self.root.destroy()


if __name__ == "__main__":
    LayoverApp()
