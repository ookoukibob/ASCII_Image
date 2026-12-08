"""Native desktop interface for ASCII_Image (Tkinter)."""
from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .core import DEFAULT_BACKGROUND, DEFAULT_CHARSET, _render_rows, image_to_ansi, image_to_text

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mpeg", ".mpg"}


class ASCIIImageApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ASCII_Image")
        self.root.geometry("1280x820")
        self.root.minsize(860, 560)
        self.root.configure(bg="#111318")
        self.source: Path | None = None
        self.kind: str | None = None
        self.capture = None
        self.gif = None
        self.gif_frame_index = 0
        self.gif_frames_total = 0
        self.playing = False
        self.after_id = None
        self.last_rows = None
        self.frame_count = 0
        self.color_tags: set[str] = set()
        self.background = DEFAULT_BACKGROUND
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#171a21")
        style.configure("TLabel", background="#171a21", foreground="#d7dce5")
        style.configure("TButton", padding=(10, 7))
        style.configure("TEntry", fieldbackground="#0e1117", foreground="#e8edf5")
        style.configure("TSpinbox", fieldbackground="#0e1117", foreground="#e8edf5")
        style.configure("TLabelframe", background="#171a21", foreground="#aeb8c8")
        style.configure("TLabelframe.Label", background="#171a21", foreground="#aeb8c8")

        header = tk.Frame(self.root, bg="#0c0e13", height=58)
        header.pack(fill="x")
        tk.Label(header, text="ASCII_Image", bg="#0c0e13", fg="#f2f4f8",
                 font=("SF Mono", 16, "bold")).pack(side="left", padx=22, pady=15)
        tk.Label(header, text="IMAGE / VIDEO → COLORED ASCII", bg="#0c0e13",
                 fg="#8994a5", font=("SF Mono", 9)).pack(side="left", padx=12)
        ttk.Button(header, text="Open file…", command=self.open_file).pack(side="right", padx=18, pady=10)

        body = ttk.Frame(self.root, padding=14)
        body.pack(fill="both", expand=True)
        side = ttk.Frame(body, width=280)
        side.pack(side="left", fill="y", padx=(0, 12))
        side.pack_propagate(False)

        source_box = ttk.LabelFrame(side, text="SOURCE", padding=12)
        source_box.pack(fill="x", pady=(0, 10))
        self.file_label = ttk.Label(source_box, text="No file selected", wraplength=230)
        self.file_label.pack(anchor="w", pady=(0, 8))
        ttk.Button(source_box, text="Choose image / video", command=self.open_file).pack(fill="x")

        settings = ttk.LabelFrame(side, text="RENDER SETTINGS", padding=12)
        settings.pack(fill="x", pady=(0, 10))
        ttk.Label(settings, text="Character width").pack(anchor="w")
        self.width_var = tk.IntVar(value=110)
        self.width_var.trace_add("write", lambda *_: self.render_current())
        ttk.Spinbox(settings, from_=24, to=240, textvariable=self.width_var, width=10,
                    command=self.render_current).pack(anchor="w", pady=(3, 10))
        ttk.Label(settings, text="Character ramp · dark → light").pack(anchor="w")
        self.charset_var = tk.StringVar(value=DEFAULT_CHARSET)
        ttk.Entry(settings, textvariable=self.charset_var).pack(fill="x", pady=(3, 10))
        self.charset_var.trace_add("write", lambda *_: self.render_current())
        row = ttk.Frame(settings)
        row.pack(fill="x")
        ttk.Label(row, text="Background").pack(side="left")
        self.bg_button = tk.Button(row, text=self.background, bg=self.background, fg="white",
                                   relief="flat", command=self.choose_background)
        self.bg_button.pack(side="right")

        motion = ttk.LabelFrame(side, text="VIDEO", padding=12)
        motion.pack(fill="x", pady=(0, 10))
        ttk.Label(motion, text="Preview FPS").pack(anchor="w")
        self.fps_var = tk.IntVar(value=12)
        ttk.Spinbox(motion, from_=1, to=30, textvariable=self.fps_var, width=10).pack(anchor="w", pady=(3, 8))
        self.play_button = ttk.Button(motion, text="▶  Play", command=self.toggle_play, state="disabled")
        self.play_button.pack(fill="x")

        exports = ttk.LabelFrame(side, text="EXPORT", padding=12)
        exports.pack(fill="x")
        ttk.Button(exports, text="Save colored ASCII (.ans)", command=self.save_ansi).pack(fill="x", pady=3)
        ttk.Button(exports, text="Save plain text (.txt)", command=self.save_text).pack(fill="x", pady=3)
        ttk.Button(exports, text="Save rendered image (.png)", command=self.save_png).pack(fill="x", pady=3)
        ttk.Button(exports, text="Export video as GIF", command=self.export_gif).pack(fill="x", pady=3)

        preview = ttk.Frame(body)
        preview.pack(side="left", fill="both", expand=True)
        bar = tk.Frame(preview, bg="#20242d", height=38)
        bar.pack(fill="x")
        tk.Label(bar, text="  OUTPUT PREVIEW", bg="#20242d", fg="#b9c3d2",
                 font=("SF Mono", 9, "bold")).pack(side="left", pady=10)
        self.info = tk.Label(bar, text="WAITING FOR SOURCE", bg="#20242d", fg="#8490a2",
                             font=("SF Mono", 9))
        self.info.pack(side="right", padx=12)
        stage = tk.Frame(preview, bg="#080a0e", highlightthickness=1, highlightbackground="#2b303b")
        stage.pack(fill="both", expand=True)
        self.output = tk.Text(stage, bg=self.background, fg="#dce2ec", insertbackground="#fff",
                              font=("Cascadia Mono", 7), wrap="none", borderwidth=0,
                              padx=16, pady=16, state="disabled", spacing1=0, spacing3=0)
        ybar = ttk.Scrollbar(stage, orient="vertical", command=self.output.yview)
        xbar = ttk.Scrollbar(stage, orient="horizontal", command=self.output.xview)
        self.output.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        self.output.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        stage.rowconfigure(0, weight=1); stage.columnconfigure(0, weight=1)
        self.status = tk.StringVar(value="Ready · files stay on your computer")
        ttk.Label(self.root, textvariable=self.status, padding=(14, 7)).pack(fill="x")

    def open_file(self):
        name = filedialog.askopenfilename(filetypes=[
            ("Images, GIFs and videos", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.gif *.mp4 *.mov *.mkv *.avi *.webm"),
            ("All files", "*.*")])
        if not name:
            return
        self.stop_video()
        self.source = Path(name)
        if self.capture:
            self.capture.release()
            self.capture = None
        self.gif = None
        suffix = self.source.suffix.lower()
        self.kind = "gif" if suffix == ".gif" else ("video" if suffix in VIDEO_SUFFIXES else "image")
        self.file_label.configure(text=self.source.name)
        if self.kind == "gif":
            try:
                self.gif = Image.open(self.source)
                self.gif_frames_total = getattr(self.gif, "n_frames", 1)
                self.gif_frame_index = 0
                self.play_button.configure(state="normal")
                self.render_gif_still()
                self.status.set(f"Animated GIF loaded · {self.gif_frames_total} frames")
            except Exception as exc:
                messagebox.showerror("GIF error", str(exc))
        elif self.kind == "video":
            try:
                import cv2
                self.capture = cv2.VideoCapture(str(self.source))
                if not self.capture.isOpened():
                    raise RuntimeError("OpenCV could not open this video.")
                self.play_button.configure(state="normal")
                self.status.set("Video loaded · press Play to preview")
                self.render_video_frame()
            except Exception as exc:
                messagebox.showerror("Video error", str(exc))
        else:
            self.play_button.configure(state="disabled")
            self.render_current()

    def config(self):
        width = self.width_var.get()
        charset = self.charset_var.get()
        if width < 1 or not charset:
            raise ValueError("Width must be positive and character ramp cannot be empty.")
        return width, charset, self.background

    def render_current(self):
        if not self.source:
            return
        try:
            width, charset, bg = self.config()
            if self.kind == "gif" and self.gif:
                self.gif.seek(max(0, self.gif_frame_index - 1))
                source = self.gif.convert("RGBA")
            elif self.kind == "image":
                source = self.source
            else:
                return
            self.last_rows = _render_rows(source, width, charset, bg)
            self.show_rows(self.last_rows)
        except Exception as exc:
            self.status.set(f"Render error: {exc}")

    def render_gif_still(self):
        if not self.gif:
            return
        self.gif.seek(self.gif_frame_index)
        width, charset, bg = self.config()
        self.last_rows = _render_rows(self.gif.convert("RGBA"), width, charset, bg)
        self.show_rows(self.last_rows)
        self.info.configure(text=f"GIF FRAME 1 / {self.gif_frames_total}")

    def render_gif_frame(self):
        if not self.gif:
            return
        self.gif.seek(self.gif_frame_index)
        duration = self.gif.info.get("duration", 100)
        width, charset, bg = self.config()
        self.last_rows = _render_rows(self.gif.convert("RGBA"), width, charset, bg)
        self.show_rows(self.last_rows)
        self.info.configure(text=f"GIF FRAME {self.gif_frame_index + 1} / {self.gif_frames_total}")
        self.gif_frame_index = (self.gif_frame_index + 1) % self.gif_frames_total
        if self.playing:
            self.after_id = self.root.after(max(1, duration), self.render_gif_frame)

    def render_video_frame(self):
        if not self.capture:
            return
        ok, frame = self.capture.read()
        if not ok:
            self.capture.set(1, 0)
            ok, frame = self.capture.read()
        if ok:
            from PIL import Image
            import cv2
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            width, charset, bg = self.config()
            self.last_rows = _render_rows(Image.fromarray(rgb), width, charset, bg)
            self.show_rows(self.last_rows)
            self.frame_count += 1
            self.info.configure(text=f"FRAME {self.frame_count:06d}")
        if self.playing:
            self.after_id = self.root.after(max(1, int(1000 / max(1, self.fps_var.get()))),
                                            self.render_video_frame)

    def show_rows(self, rows):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(bg=self.background)
        for y, row in enumerate(rows):
            x = 0
            while x < len(row):
                char, color = row[x]
                end = x + 1
                while end < len(row) and row[end][1] == color:
                    end += 1
                tag = f"c_{color[0]:02x}{color[1]:02x}{color[2]:02x}"
                if tag not in self.color_tags:
                    self.output.tag_configure(tag, foreground="#%02x%02x%02x" % color)
                    self.color_tags.add(tag)
                self.output.insert("end", "".join(item[0] for item in row[x:end]), tag)
                x = end
            if y != len(rows) - 1:
                self.output.insert("end", "\n")
        self.output.configure(state="disabled")
        height = len(rows)
        width = len(rows[0]) if rows else 0
        self.info.configure(text=f"{width} × {height} CHARACTERS")
        self.status.set(f"Rendered {width * height:,} characters")

    def choose_background(self):
        picked = colorchooser.askcolor(self.background, title="ASCII background")
        if picked and picked[1]:
            self.background = picked[1]
            self.bg_button.configure(text=self.background, bg=self.background)
            self.render_current()

    def toggle_play(self):
        if self.playing:
            self.stop_video()
        else:
            self.playing = True
            self.play_button.configure(text="Ⅱ  Pause")
            if self.kind == "gif":
                self.render_gif_frame()
            else:
                self.render_video_frame()

    def stop_video(self):
        self.playing = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if hasattr(self, "play_button"):
            self.play_button.configure(text="▶  Play")

    def save_ansi(self):
        if not self.source:
            return
        path = filedialog.asksaveasfilename(defaultextension=".ans", filetypes=[("ANSI text", "*.ans"), ("Text", "*.txt")])
        if path:
            try:
                width, charset, bg = self.config()
                if self.kind == "image":
                    result = image_to_ansi(self.source, width, charset, bg)
                else:
                    result = self.rows_to_ansi(self.last_rows or [])
                Path(path).write_text(result, encoding="utf-8")
                self.status.set(f"Saved {Path(path).name}")
            except Exception as exc:
                messagebox.showerror("Export error", str(exc))

    @staticmethod
    def rows_to_ansi(rows):
        return "\n".join("".join(f"\x1b[38;2;{r};{g};{b}m{c}" for c, (r,g,b) in row) + "\x1b[0m" for row in rows)

    def save_text(self):
        if not self.source:
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")])
        if path:
            rows = self.last_rows or []
            Path(path).write_text("\n".join("".join(c for c, _ in row) for row in rows), encoding="utf-8")
            self.status.set(f"Saved {Path(path).name}")

    def rows_to_image(self, rows):
        try:
            font = ImageFont.truetype("DejaVuSansMono.ttf", 10)
        except OSError:
            font = ImageFont.load_default()
        cell_w, cell_h = 7, 12
        image = Image.new("RGB", (len(rows[0]) * cell_w, len(rows) * cell_h), self.background)
        draw = ImageDraw.Draw(image)
        for y, row in enumerate(rows):
            for x, (char, color) in enumerate(row):
                draw.text((x * cell_w, y * cell_h), char, fill=color, font=font)
        return image

    def save_png(self):
        if not self.last_rows:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if path:
            self.rows_to_image(self.last_rows).save(path)
            self.status.set(f"Saved {Path(path).name}")

    def export_gif(self):
        if not self.source or self.kind not in {"video", "gif"}:
            messagebox.showinfo("Animation export", "Open a video or animated GIF first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".gif", filetypes=[("Animated GIF", "*.gif")])
        if not path:
            return
        try:
            fps = max(1, self.fps_var.get())
            frames, durations = [], []
            width, charset, bg = self.config()
            if self.kind == "gif":
                with Image.open(self.source) as animated:
                    total = getattr(animated, "n_frames", 1)
                    source_durations = []
                    for frame_index in range(total):
                        animated.seek(frame_index)
                        source_durations.append(max(1, animated.info.get("duration", 100)))
                    average_fps = 1000 / (sum(source_durations) / max(1, total))
                    step = max(1, round(average_fps / fps), (total + 299) // 300)
                    for index in range(0, total, step):
                        animated.seek(index)
                        rows = _render_rows(animated.convert("RGBA"), width, charset, bg)
                        frames.append(self.rows_to_image(rows).convert("RGB"))
                        durations.append(sum(source_durations[index:index + step]))
                        if len(frames) >= 300:
                            break
            else:
                import cv2
                cap = cv2.VideoCapture(str(self.source))
                source_fps = cap.get(cv2.CAP_PROP_FPS) or fps
                step = max(1, round(source_fps / fps))
                index = 0
                while len(frames) < 300:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    if index % step == 0:
                        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        rows = _render_rows(Image.fromarray(rgb), width, charset, bg)
                        frames.append(self.rows_to_image(rows).convert("RGB"))
                        durations.append(int(1000 / fps))
                    index += 1
                cap.release()
            if not frames:
                raise RuntimeError("No video frames were decoded.")
            frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=False)
            self.status.set(f"Exported {len(frames)} frames to {Path(path).name}")
        except Exception as exc:
            messagebox.showerror("GIF export error", str(exc))

    def close(self):
        self.stop_video()
        if self.capture:
            self.capture.release()
        if self.gif:
            self.gif.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    ASCIIImageApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
