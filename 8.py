import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import numpy as np
import math
import os

class ImageTransformApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Аффинные преобразования с интерполяцией")
        self.root.geometry("1100x750")

        self.original_image = None
        self.result_image = None

        self.create_widgets()

    def create_widgets(self):
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)

        tk.Button(control_frame, text="Загрузить изображение", command=self.load_image).pack(side=tk.LEFT, padx=5)

        param_frame = tk.Frame(self.root)
        param_frame.pack(pady=5)

        tk.Label(param_frame, text="Масштаб (sx, sy):").pack(side=tk.LEFT, padx=(10, 5))
        self.scale_x = tk.DoubleVar(value=1.0)
        self.scale_y = tk.DoubleVar(value=1.0)
        tk.Spinbox(param_frame, from_=0.1, to=2.0, increment=0.1, textvariable=self.scale_x, width=5).pack(side=tk.LEFT)
        tk.Spinbox(param_frame, from_=0.1, to=2.0, increment=0.1, textvariable=self.scale_y, width=5).pack(side=tk.LEFT, padx=(5, 20))

        tk.Label(param_frame, text="Поворот (°):").pack(side=tk.LEFT)
        self.angle = tk.DoubleVar(value=0.0)
        tk.Spinbox(param_frame, from_=-180, to=180, increment=15, textvariable=self.angle, width=6).pack(side=tk.LEFT, padx=(5, 20))

        tk.Label(param_frame, text="Скос (shx, shy):").pack(side=tk.LEFT)
        self.skew_x = tk.DoubleVar(value=0.0)
        self.skew_y = tk.DoubleVar(value=0.0)
        tk.Spinbox(param_frame, from_=-0.5, to=0.5, increment=0.1, textvariable=self.skew_x, width=5).pack(side=tk.LEFT)
        tk.Spinbox(param_frame, from_=-0.5, to=0.5, increment=0.1, textvariable=self.skew_y, width=5).pack(side=tk.LEFT, padx=(5, 20))

        interp_frame = tk.Frame(self.root)
        interp_frame.pack(pady=5)
        tk.Label(interp_frame, text="Метод интерполяции:").pack(side=tk.LEFT, padx=(10, 5))
        self.interp_method = tk.StringVar(value="nearest")
        ttk.Combobox(interp_frame, textvariable=self.interp_method,
                     values=["nearest", "bilinear", "bicubic"], state="readonly", width=10).pack(side=tk.LEFT)

        tk.Button(self.root, text="Применить преобразование", command=self.apply_transform).pack(pady=5)

        self.save_btn = tk.Button(self.root, text="Сохранить результат", command=self.save_image, state=tk.DISABLED)
        self.save_btn.pack(pady=5)

        canvas_frame = tk.Frame(self.root)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.canvas_orig = tk.Canvas(canvas_frame, bg='lightgray', width=400, height=400)
        self.canvas_orig.pack(side=tk.LEFT, padx=5)

        self.canvas_res = tk.Canvas(canvas_frame, bg='lightgray', width=400, height=400)
        self.canvas_res.pack(side=tk.LEFT, padx=5)

        self.info_label = tk.Label(self.root, text="Загрузите изображение", anchor="w")
        self.info_label.pack(fill=tk.X, padx=10, pady=5)

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Выберите изображение",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.ppm")]
        )
        if not path:
            return
        try:
            if path.lower().endswith('.ppm'):
                self.original_image = self.read_ppm_file(path)
            else:
                self.original_image = Image.open(path).convert('RGB')
            # Ограничение размера для производительности
            if self.original_image.size[0] > 600 or self.original_image.size[1] > 600:
                self.original_image = self.original_image.resize((600, 600), Image.LANCZOS)
                messagebox.showinfo("Инфо", "Изображение уменьшено до 600×600 для ускорения обработки.")
            self.display_image(self.original_image, self.canvas_orig)
            self.info_label.config(text=f"Загружено: {os.path.basename(path)} | Размер: {self.original_image.size}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить изображение:\n{e}")

    def read_ppm_file(self, filename):
        with open(filename, 'r') as f:
            lines = f.readlines()

        idx = 0
        while idx < len(lines):
            line = lines[idx].strip()
            if line and not line.startswith('#'):
                break
            idx += 1

        if line != 'P3':
            raise ValueError("Поддерживается только текстовый формат P3")

        idx += 1
        while idx < len(lines) and lines[idx].strip().startswith('#'):
            idx += 1

        width, height = map(int, lines[idx].split())
        idx += 1
        max_val = int(lines[idx].strip())
        idx += 1

        pixels = []
        for i in range(idx, len(lines)):
            pixels.extend(map(int, lines[i].split()))

        if len(pixels) != width * height * 3:
            raise ValueError("Неверное количество пикселей")

        if max_val != 255:
            pixels = [int(255 * p / max_val) for p in pixels]

        img_array = np.array(pixels, dtype=np.uint8).reshape((height, width, 3))
        return Image.fromarray(img_array, 'RGB')

    def display_image(self, pil_img, canvas):
        img_thumb = pil_img.copy()
        img_thumb.thumbnail((400, 400), Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(img_thumb)
        canvas.image = tk_img
        canvas.create_image(200, 200, image=tk_img)

    def apply_transform(self):
        if self.original_image is None:
            return

        # Отключаем кнопку, чтобы избежать повторного запуска
        self.root.config(cursor="watch")
        self.root.update()

        try:
            img_np = np.array(self.original_image).astype(np.float32)
            h, w = img_np.shape[:2]

            sx, sy = self.scale_x.get(), self.scale_y.get()
            angle_rad = math.radians(self.angle.get())
            shx, shy = self.skew_x.get(), self.skew_y.get()

            cx, cy = w / 2, h / 2
            T1 = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]])
            R = np.array([[math.cos(angle_rad), -math.sin(angle_rad), 0],
                          [math.sin(angle_rad),  math.cos(angle_rad), 0],
                          [0, 0, 1]])
            T2 = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]])
            S = np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]])
            Sk = np.array([[1, shx, 0], [shy, 1, 0], [0, 0, 1]])

            M = T2 @ R @ T1 @ S @ Sk
            M_inv = np.linalg.inv(M)

            corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]).T
            new_corners = M @ corners
            min_x, min_y = new_corners[0].min(), new_corners[1].min()
            max_x, max_y = new_corners[0].max(), new_corners[1].max()
            out_w = int(np.ceil(max_x - min_x))
            out_h = int(np.ceil(max_y - min_y))

            # Защита от слишком больших изображений
            if out_w > 800 or out_h > 800:
                messagebox.showwarning("Предупреждение", "Результат слишком большой (>800px). Уменьшите параметры.")
                return

            out_img = np.zeros((out_h, out_w, 3), dtype=np.float32)
            method = self.interp_method.get()

            for y in range(out_h):
                for x in range(out_w):
                    src_vec = M_inv @ np.array([x + min_x, y + min_y, 1])
                    src_x, src_y = src_vec[0], src_vec[1]
                    if 0 <= src_x < w - 1e-5 and 0 <= src_y < h - 1e-5:
                        if method == "nearest":
                            val = img_np[int(round(src_y)), int(round(src_x))]
                        elif method == "bilinear":
                            val = self.bilinear_interp(img_np, src_x, src_y)
                        elif method == "bicubic":
                            val = self.bicubic_interp(img_np, src_x, src_y)
                        else:
                            val = [0, 0, 0]
                        out_img[y, x] = val

            out_img = np.clip(out_img, 0, 255).astype(np.uint8)
            self.result_image = Image.fromarray(out_img)
            self.display_image(self.result_image, self.canvas_res)
            self.save_btn.config(state=tk.NORMAL)

        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при преобразовании:\n{e}")
        finally:
            self.root.config(cursor="")

    def bilinear_interp(self, img, x, y):
        x0, y0 = int(x), int(y)
        x1, y1 = min(x0 + 1, img.shape[1] - 1), min(y0 + 1, img.shape[0] - 1)
        dx, dy = x - x0, y - y0

        p00 = img[y0, x0]
        p01 = img[y0, x1]
        p10 = img[y1, x0]
        p11 = img[y1, x1]

        return (1 - dx) * (1 - dy) * p00 + dx * (1 - dy) * p01 + \
               (1 - dx) * dy * p10 + dx * dy * p11

    def bicubic_interp(self, img, x, y):
        def cubic_weight(t):
            t = abs(t)
            if t <= 1:
                return (1.5 * t - 2.5) * t * t + 1
            elif t < 2:
                return ((-0.5 * t + 2.5) * t - 4) * t + 2
            else:
                return 0

        x0 = int(np.floor(x))
        y0 = int(np.floor(y))

        out = np.zeros(3)
        for i in [-1, 0, 1, 2]:
            for j in [-1, 0, 1, 2]:
                xi = min(max(x0 + i, 0), img.shape[1] - 1)
                yj = min(max(y0 + j, 0), img.shape[0] - 1)
                weight = cubic_weight(i - (x - x0)) * cubic_weight(j - (y - y0))
                out += weight * img[yj, xi]
        return out

    def save_image(self):
        if self.result_image is None:
            messagebox.showwarning("Предупреждение", "Нет изображения для сохранения")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".ppm",
            filetypes=[
                ("PPM files (P3)", "*.ppm"),
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("All files", "*.*")
            ]
        )
        if not path:
            return
        try:
            if path.lower().endswith('.ppm'):
                self.write_ppm_file(self.result_image, path)
                messagebox.showinfo("Успех", f"Изображение сохранено в формате PPM (P3):\n{path}")
            else:
                self.result_image.save(path)
                messagebox.showinfo("Успех", f"Изображение сохранено:\n{path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить:\n{e}")

    def write_ppm_file(self, pil_image, filename):
        img_np = np.array(pil_image)
        height, width = img_np.shape[:2]
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("P3\n")
            f.write("# Аффинное преобразование с интерполяцией\n")
            f.write(f"# Размер: {width} x {height}\n")
            f.write("255\n")
            for y in range(height):
                row = img_np[y]
                rgb_line = []
                for pixel in row:
                    r, g, b = pixel[0], pixel[1], pixel[2]
                    rgb_line.append(f"{r} {g} {b}")
                f.write(" ".join(rgb_line) + "\n")

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageTransformApp(root)
    root.mainloop()