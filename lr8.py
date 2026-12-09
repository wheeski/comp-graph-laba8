import tkinter as tk
from tkinter import ttk, filedialog
from tkinter.messagebox import showinfo
import math


class ImageInterpolationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Интерполяция изображений - Аффинные преобразования")
        self.root.geometry("1400x900")

        self.original_image_data = None
        self.transformed_image_data = None
        self.display_images = {}  

        self.create_interface()

    def create_interface(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        control_frame = ttk.Frame(main_frame)
        control_frame.pack(pady=(0, 10))

        ttk.Button(control_frame, text="Открыть изображение",
                   command=self.open_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Сохранить результат",
                   command=self.save_image).pack(side=tk.LEFT, padx=5)
        self.no_crop_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(control_frame, text="Без обрезания по углам", variable=self.no_crop_var).pack(side=tk.LEFT, padx=5)


        params_frame = ttk.Frame(main_frame)
        params_frame.pack(pady=(0, 10))

        ttk.Label(params_frame, text="Масштаб:").grid(row=0, column=0, padx=5, pady=2, sticky=tk.W)
        self.scale_var = tk.DoubleVar(value=1.5)
        ttk.Entry(params_frame, textvariable=self.scale_var, width=8).grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(params_frame, text="Угол поворота (°):").grid(row=0, column=2, padx=5, pady=2, sticky=tk.W)
        self.rotate_var = tk.DoubleVar(value=30)
        ttk.Entry(params_frame, textvariable=self.rotate_var, width=8).grid(row=0, column=3, padx=5, pady=2)

        ttk.Label(params_frame, text="Угол скоса (°):").grid(row=0, column=4, padx=5, pady=2, sticky=tk.W)
        self.skew_var = tk.DoubleVar(value=15)
        ttk.Entry(params_frame, textvariable=self.skew_var, width=8).grid(row=0, column=5, padx=5, pady=2)

        self.interpolation_var = tk.StringVar(value="ближайший сосед")
        methods_frame = ttk.Frame(main_frame)
        methods_frame.pack(pady=8)
        for method in ("ближайший сосед", "билинейная", "бикубическая"):
            ttk.Button(methods_frame, text=method.capitalize(),
                       command=lambda m=method: self.process_method(m)).pack(side=tk.LEFT, padx=5)
        self.formula_help = tk.Canvas(methods_frame, width=22, height=22,
                                      highlightthickness=0, cursor="hand2")
        self.formula_help.pack(side=tk.LEFT, padx=(0, 5))
        self.formula_help.create_oval(2, 2, 20, 20, outline="#888888")
        self.formula_help.create_text(11, 11, text="!", fill="#777777", font=("Arial", 10, "bold"))
        self.formula_help.bind("<Button-1>", self.show_formula_note)


        images_frame = ttk.Frame(main_frame)
        images_frame.pack(fill=tk.BOTH, expand=True)

        original_frame = ttk.Frame(images_frame)
        original_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        self.original_container = tk.Frame(original_frame, bg="white")
        self.original_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.original_canvas = tk.Canvas(self.original_container, bg="white",
                                         highlightthickness=0)
        self.original_canvas.pack(fill=tk.BOTH, expand=True)
        self.original_size_label = tk.Label(self.original_canvas, text="", fg="#888888", bg="white", font=("Segoe UI", 11))
        self.original_size_label.place(relx=.5, y=10, anchor=tk.N)


        transformed_frame = ttk.Frame(images_frame)
        transformed_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

        self.transformed_container = tk.Frame(transformed_frame, bg="white")
        self.transformed_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.transformed_canvas = tk.Canvas(self.transformed_container, bg="white",
                                            highlightthickness=0)
        self.transformed_canvas.pack(fill=tk.BOTH, expand=True)
        self.transformed_size_label = tk.Label(self.transformed_canvas, text="", fg="#888888", bg="white", font=("Segoe UI", 11))
        self.transformed_size_label.place(relx=.5, y=10, anchor=tk.N)


    def show_formula_note(self, event=None):
        showinfo("Формула бикубической интерполяции",
                 "Не уверен, что правильно понял формулу в методичке: возможно, это не ошибки, "
                 "но я заметил несколько несоответствий.\n\n"
                 "В c14 написано xy вместо ab. Точка f(l−1, k+2) повторяется при c14 и c15, "
                 "а f(l+2, k−1) пропущена. Некоторые коэффициенты, похоже, переставлены "
                 "относительно координат соседних пикселей.\n\n"
                 "Я использовал согласованные коэффициенты для всех 16 точек сетки 4×4.")

    def preview_note(self, original, preview):
        percent = 100*preview.width()/original.width()
        return f"(Превью показано в масштабе {percent:.0f}% от размера файла)"

    def process_method(self, method):
        self.interpolation_var.set(method)
        self.apply_transformation()

    def open_image(self):
        file_path = filedialog.askopenfilename(
            title="Выберите изображение",
            filetypes=[("PPM файлы", "*.ppm"), ("Все файлы", "*.*")]
        )

        if not file_path:
            return

        try:
            with open(file_path, 'rb') as f:
                def token():
                    value = bytearray()
                    while True:
                        ch = f.read(1)
                        if not ch:
                            raise ValueError("Неполный заголовок PPM")
                        if ch == b'#':
                            f.readline()
                        elif not ch.isspace():
                            value.extend(ch)
                            break
                    while True:
                        ch = f.read(1)
                        if not ch or ch.isspace():
                            if ch == b'\r' and f.peek(1)[:1] == b'\n':
                                f.read(1)
                            return bytes(value)
                        value.extend(ch)
                if token() != b'P6':
                    raise ValueError("Поддерживаются только P6 PPM файлы")
                width, height = int(token()), int(token())
                max_color = token()
                maximum = int(max_color)
                if width <= 0 or height <= 0 or width*height > 12_000_000:
                    raise ValueError("Неверные или слишком большие размеры изображения")
                if not 1 <= maximum <= 255:
                    raise ValueError("Поддерживается глубина цвета до 8 бит на канал")
                pixel_data = f.read(width*height*3)
                if len(pixel_data) != width*height*3:
                    raise ValueError("В PPM не хватает пиксельных данных")
                if maximum != 255:
                    pixel_data = bytes(round(v*255/maximum) for v in pixel_data)
                max_color = b'255'

            self.original_image_data = {
                'width': width,
                'height': height,
                'pixels': list(pixel_data),
                'max_color': max_color
            }

            self.display_original_image()


        except Exception as e:
            showinfo("Ошибка", f"Не удалось загрузить изображение: {e}")

    def display_original_image(self):
        if not self.original_image_data:
            return

        image_data = self.create_ppm_data(
            self.original_image_data['width'],
            self.original_image_data['height'],
            self.original_image_data['pixels']
        )

        photo = tk.PhotoImage(data=image_data)
        self.display_images['original'] = photo  

        scaled_photo = self.scale_image_to_fit_canvas(photo, self.original_canvas)
        self.display_images['original_scaled'] = scaled_photo

        self.original_canvas.delete("all")

        self.original_canvas.update()
        canvas_width = self.original_canvas.winfo_width()
        canvas_height = self.original_canvas.winfo_height()

        x = canvas_width // 2
        y = canvas_height // 2

        self.original_canvas.create_image(x, y, image=scaled_photo, anchor=tk.CENTER)
        data = self.original_image_data
        self.original_size_label.config(text=f"{data['width']} × {data['height']} пикселей · Масштаб: 1× (исходное)\n{self.preview_note(photo, scaled_photo)}")

    def display_transformed_image(self):
        if not self.transformed_image_data:
            return

        image_data = self.create_ppm_data(
            self.transformed_image_data['width'],
            self.transformed_image_data['height'],
            self.transformed_image_data['pixels']
        )

        photo = tk.PhotoImage(data=image_data)
        self.display_images['transformed'] = photo

        scaled_photo = self.scale_image_to_fit_canvas(photo, self.transformed_canvas)
        self.display_images['transformed_scaled'] = scaled_photo

        self.transformed_canvas.delete("all")

        self.transformed_canvas.update()
        canvas_width = self.transformed_canvas.winfo_width()
        canvas_height = self.transformed_canvas.winfo_height()

        x = canvas_width // 2
        y = canvas_height // 2

        self.transformed_canvas.create_image(x, y, image=scaled_photo, anchor=tk.CENTER)
        data = self.transformed_image_data
        if data.get("no_crop"):
            text = (f"С обрезанием: {data['cropped_width']} × {data['cropped_height']} пикселей · Масштаб: {data['scale']:g}×\n"
                    f"Без обрезания: {data['width']} × {data['height']} пикселей")
        else:
            text = f"{data['width']} × {data['height']} пикселей · Масштаб: {data['scale']:g}×"
        self.transformed_size_label.config(text=text+"\n"+self.preview_note(photo, scaled_photo))


    def scale_image_to_fit_canvas(self, photo, canvas):
        canvas.update()
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()

        if canvas_width <= 10:
            canvas_width = 400
        if canvas_height <= 10:
            canvas_height = 400

        image_width = photo.width()
        image_height = photo.height()

        scale_x = canvas_width / image_width
        scale_y = canvas_height / image_height
        scale = min(scale_x, scale_y)  

        if scale < 1:
            subsample = math.ceil(1 / scale)
            return photo.subsample(subsample)
        else:
            scale = min(scale, 2.0)
            zoom = int(scale)
            return photo.zoom(zoom)

    def apply_transformation(self):
        if not self.original_image_data:
            showinfo("Ошибка", "Сначала откройте изображение")
            return

        try:
            scale = self.scale_var.get()
            angle = self.rotate_var.get()
            skew_angle = self.skew_var.get()
            method_ru = self.interpolation_var.get()

            method_map = {
                "ближайший сосед": "nearest",
                "билинейная": "bilinear",
                "бикубическая": "bicubic"
            }
            method = method_map.get(method_ru, "bilinear")

            result = self.affine_transform(
                self.original_image_data,
                scale, angle, skew_angle, method, self.no_crop_var.get()
            )

            result["scale"] = scale
            result["no_crop"] = self.no_crop_var.get()
            result["cropped_width"] = max(1, round(self.original_image_data['width']*scale))
            result["cropped_height"] = max(1, round(self.original_image_data['height']*scale))
            self.transformed_image_data = result

            self.display_transformed_image()


        except Exception as e:
            showinfo("Ошибка", f"Ошибка при преобразовании: {e}")

    def affine_transform(self, image_data, scale, angle, skew_angle, method, no_crop=False):
        if not all(math.isfinite(v) for v in (scale, angle, skew_angle)) or scale <= 0:
            raise ValueError("Масштаб должен быть положительным, параметры — конечными числами")
        if abs(math.cos(math.radians(skew_angle))) < 1e-8:
            raise ValueError("Угол скоса не должен быть равен 90° + 180°k")
        width, height = image_data['width'], image_data['height']
        pixels = image_data['pixels']

        new_width = max(1, round(width * scale))
        new_height = max(1, round(height * scale))

        if new_width*new_height > 12_000_000:
            raise ValueError("Слишком большой результат; уменьшите масштаб")

        phi = math.radians(angle)
        skew_phi = math.radians(skew_angle)
        skew = math.tan(skew_phi)
        cosine, sine = math.cos(-phi), math.sin(-phi)

        if no_crop:
            forward_cos, forward_sin = math.cos(phi), math.sin(phi)
            corners = []
            for x, y in ((-width/2, -height/2), (width/2, -height/2),
                         (width/2, height/2), (-width/2, height/2)):
                xr = scale*(x*forward_cos-y*forward_sin)
                yr = scale*(x*forward_sin+y*forward_cos)
                corners.append((xr+skew*yr, yr))
            new_width = max(1, math.ceil(max(x for x, y in corners)-min(x for x, y in corners)-1e-9))
            new_height = max(1, math.ceil(max(y for x, y in corners)-min(y for x, y in corners)-1e-9))
            if new_width*new_height > 12_000_000:
                raise ValueError("Слишком большой результат; уменьшите масштаб")

        center_x_orig = (width-1) / 2
        center_y_orig = (height-1) / 2
        center_x_new = (new_width-1) / 2
        center_y_new = (new_height-1) / 2

        bg_r, bg_g, bg_b = 255, 255, 255

        new_pixels = [bg_r, bg_g, bg_b] * (new_width * new_height)

        for y_new in range(new_height):
            for x_new in range(new_width):
                x_rel = x_new - center_x_new
                y_rel = y_new - center_y_new

                x_unskew = x_rel - y_rel * skew
                y_unskew = y_rel

                x_unrot = x_unskew * cosine - y_unskew * sine
                y_unrot = x_unskew * sine + y_unskew * cosine

                x_orig = x_unrot / scale + center_x_orig
                y_orig = y_unrot / scale + center_y_orig

                if -.5 <= x_orig <= width-.5 and -.5 <= y_orig <= height-.5:
                    x_orig = min(width-1, max(0, x_orig))
                    y_orig = min(height-1, max(0, y_orig))
                    if method == "nearest":
                        color = self.nearest_neighbor_interpolation(pixels, width, height, x_orig, y_orig)
                    elif method == "bilinear":
                        color = self.bilinear_interpolation(pixels, width, height, x_orig, y_orig)
                    elif method == "bicubic":
                        color = self.bicubic_interpolation(pixels, width, height, x_orig, y_orig)
                    else:
                        color = (bg_r, bg_g, bg_b)

                    idx = (y_new * new_width + x_new) * 3
                    new_pixels[idx] = color[0]
                    new_pixels[idx + 1] = color[1]
                    new_pixels[idx + 2] = color[2]

        return {
            'width': new_width,
            'height': new_height,
            'pixels': new_pixels,
            'max_color': image_data['max_color']
        }

    def nearest_neighbor_interpolation(self, pixels, width, height, x, y):
        x_round = min(max(0, round(x)), width - 1)
        y_round = min(max(0, round(y)), height - 1)

        idx = (y_round * width + x_round) * 3
        return (pixels[idx], pixels[idx + 1], pixels[idx + 2])

    def bilinear_interpolation(self, pixels, width, height, x, y):
        x0 = int(math.floor(x))
        y0 = int(math.floor(y))
        x1 = min(x0 + 1, width - 1)
        y1 = min(y0 + 1, height - 1)

        a = x - x0
        b = y - y0

        def get_pixel_color(x_coord, y_coord):
            if 0 <= x_coord < width and 0 <= y_coord < height:
                idx = (y_coord * width + x_coord) * 3
                return (pixels[idx], pixels[idx + 1], pixels[idx + 2])
            else:
                x_coord = min(width-1, max(0, x_coord))
                y_coord = min(height-1, max(0, y_coord))
                idx = (y_coord*width+x_coord)*3
                return tuple(pixels[idx:idx+3])

        c00 = get_pixel_color(x0, y0)
        c10 = get_pixel_color(x1, y0)
        c01 = get_pixel_color(x0, y1)
        c11 = get_pixel_color(x1, y1)

        top_r = c00[0] * (1 - a) + c10[0] * a
        top_g = c00[1] * (1 - a) + c10[1] * a
        top_b = c00[2] * (1 - a) + c10[2] * a

        bottom_r = c01[0] * (1 - a) + c11[0] * a
        bottom_g = c01[1] * (1 - a) + c11[1] * a
        bottom_b = c01[2] * (1 - a) + c11[2] * a

        final_r = top_r * (1 - b) + bottom_r * b
        final_g = top_g * (1 - b) + bottom_g * b
        final_b = top_b * (1 - b) + bottom_b * b

        return (int(final_r), int(final_g), int(final_b))

    def bicubic_interpolation(self, pixels, width, height, x, y):
        l, k = math.floor(x), math.floor(y)
        a, b = x-l, y-k
        xm = -a*(a-1)*(a-2)/6
        x0 = (a+1)*(a-1)*(a-2)/2
        x1 = -(a+1)*a*(a-2)/2
        x2 = (a+1)*a*(a-1)/6
        ym = -b*(b-1)*(b-2)/6
        y0 = (b+1)*(b-1)*(b-2)/2
        y1 = -(b+1)*b*(b-2)/2
        y2 = (b+1)*b*(b-1)/6
        c1 = x0*y0
        c2 = x0*y1
        c3 = x1*y0
        c4 = x1*y1
        c5 = x0*ym
        c6 = xm*y0
        c7 = x1*ym
        c8 = xm*y1
        c9 = x0*y2
        c10 = x2*y0
        c11 = xm*ym
        c12 = x1*y2
        c13 = x2*y1
        c14 = xm*y2
        c15 = x2*ym
        c16 = x2*y2
        terms = ((c1,l,k), (c2,l,k+1), (c3,l+1,k), (c4,l+1,k+1),
                 (c5,l,k-1), (c6,l-1,k), (c7,l+1,k-1), (c8,l-1,k+1),
                 (c9,l,k+2), (c10,l+2,k), (c11,l-1,k-1), (c12,l+1,k+2),
                 (c13,l+2,k+1), (c14,l-1,k+2), (c15,l+2,k-1), (c16,l+2,k+2))
        result = [0.0, 0.0, 0.0]
        for coefficient, column, row in terms:
            column = min(width-1, max(0, column))
            row = min(height-1, max(0, row))
            index = (row*width+column)*3
            for channel in range(3):
                result[channel] += coefficient*pixels[index+channel]
        return tuple(max(0, min(255, round(v))) for v in result)

    def create_ppm_data(self, width, height, pixels):
        header = f"P6\n{width} {height}\n255\n".encode()
        if isinstance(pixels, list):
            pixels = bytes(pixels)
        return header + pixels

    def save_image(self):
        if not self.transformed_image_data:
            showinfo("Ошибка", "Нет преобразованного изображения для сохранения")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".ppm",
            filetypes=[("PPM файлы", "*.ppm"), ("Все файлы", "*.*")],
            title="Сохранить преобразованное изображение"
        )

        if not file_path:
            return

        try:
            with open(file_path, 'wb') as f:
                f.write(self.create_ppm_data(
                    self.transformed_image_data['width'],
                    self.transformed_image_data['height'],
                    self.transformed_image_data['pixels']
                ))
            showinfo("Успех", f"Изображение сохранено: {file_path}")
        except Exception as e:
            showinfo("Ошибка", f"Не удалось сохранить изображение: {e}")


def main():
    root = tk.Tk()
    app = ImageInterpolationApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()