import os
import re
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

from .crypto_core import decrypt_file, encrypt_file


ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKGROUND_IMAGE_CANDIDATES = (
    os.path.join(BASE_DIR, "assets", "background.png"),
    os.path.join(BASE_DIR, "assets", "background.jpg"),
    os.path.join(BASE_DIR, "background.png"),
    os.path.join(BASE_DIR, "background.jpg"),
    os.path.join(BASE_DIR, "old_background.png"),
    os.path.join(BASE_DIR, "old_background.jpg"),
)


class BottomBackground(tk.Canvas):
    def __init__(self, master, **kwargs):
        super().__init__(master, highlightthickness=0, bd=0, **kwargs)
        self.bind("<Configure>", self.draw_background)

    def draw_background(self, event=None):
        self.delete("all")
        width = self.winfo_width()
        height = self.winfo_height()
        if width <= 1 or height <= 1:
            return

        left = (166, 235, 231)
        right = (55, 190, 226)
        for x in range(width):
            ratio = x / max(width - 1, 1)
            red = int(left[0] + (right[0] - left[0]) * ratio)
            green = int(left[1] + (right[1] - left[1]) * ratio)
            blue = int(left[2] + (right[2] - left[2]) * ratio)
            self.create_line(x, 0, x, height, fill=f"#{red:02x}{green:02x}{blue:02x}")

        self.draw_dot_field(width, height)
        self.draw_diamond_cluster(width, height)

    def draw_dot_field(self, width, height):
        spacing = max(14, int(min(width, height) * 0.035))
        max_radius = max(2, int(spacing * 0.28))

        for area_top, area_bottom, fade_from in (
            (0, int(height * 0.34), 0.02),
            (int(height * 0.58), height, 0.00),
        ):
            y = area_top
            while y < area_bottom:
                x = 0
                while x < int(width * 0.36):
                    x_ratio = x / max(width * 0.36, 1)
                    y_ratio = abs((y - area_top) / max(area_bottom - area_top, 1) - fade_from)
                    radius = int(max_radius * max(0.18, 1 - x_ratio * 1.35 - y_ratio * 0.20))
                    if radius > 0:
                        self.create_oval(
                            x - radius,
                            y - radius,
                            x + radius,
                            y + radius,
                            fill="#efffff",
                            outline="",
                        )
                    x += spacing
                y += spacing

    def draw_diamond_cluster(self, width, height):
        stroke = "#f3ffff"
        fill = "#bff3f6"
        origin_x = int(width * 0.74)
        origin_y = int(height * 0.08)
        unit = max(16, int(min(width, height) * 0.055))

        diamonds = [
            (0, 0, 1.00, True),
            (1.7, 0.6, 1.55, False),
            (3.0, 0.8, 0.85, True),
            (1.1, 2.1, 0.75, False),
            (2.4, 2.1, 1.00, True),
            (3.8, 2.3, 1.35, False),
            (0.2, 3.8, 0.90, True),
            (1.7, 3.8, 1.20, False),
            (3.2, 4.2, 0.75, True),
            (4.5, 4.0, 1.10, False),
            (2.0, 5.9, 1.45, False),
            (3.9, 6.0, 0.95, True),
        ]

        for dx, dy, scale, is_filled in diamonds:
            cx = origin_x + int(dx * unit)
            cy = origin_y + int(dy * unit)
            size = int(unit * scale)
            points = [
                cx,
                cy - size,
                cx + size,
                cy,
                cx,
                cy + size,
                cx - size,
                cy,
            ]
            self.create_polygon(
                *points,
                fill=fill if is_filled else "",
                outline=stroke,
                width=2,
            )

        lines = [
            (origin_x - unit, origin_y + int(unit * 2.4), origin_x + int(unit * 5.4), origin_y + int(unit * 6.7)),
            (origin_x + int(unit * 0.4), origin_y - unit, origin_x + int(unit * 5.7), origin_y + int(unit * 4.2)),
            (origin_x + int(unit * 3.6), origin_y + int(unit * 2.7), origin_x + int(unit * 6.2), origin_y + int(unit * 2.7)),
        ]
        for x1, y1, x2, y2 in lines:
            self.create_line(x1, y1, x2, y2, fill=stroke, width=2)
            self.create_oval(x1 - 3, y1 - 3, x1 + 3, y1 + 3, fill=stroke, outline="")
            self.create_oval(x2 - 3, y2 - 3, x2 + 3, y2 + 3, fill=stroke, outline="")


class ImageBackground(BottomBackground):
    def __init__(self, master, image_path, **kwargs):
        super().__init__(master, **kwargs)
        self.image_path = image_path
        self.source_image = None
        self.photo_image = None

        if Image is not None:
            self.source_image = Image.open(image_path)
        else:
            self.photo_image = tk.PhotoImage(file=image_path)

    def draw_background(self, event=None):
        width = self.winfo_width()
        height = self.winfo_height()
        if width <= 1 or height <= 1:
            return

        self.delete("all")

        if self.source_image is not None:
            image = self.resize_to_cover(self.source_image, width, height)
            self.photo_image = ImageTk.PhotoImage(image)
            self.create_image(0, 0, image=self.photo_image, anchor="nw")
            return

        self.create_image(
            width // 2,
            height // 2,
            image=self.photo_image,
            anchor="center",
        )

    @staticmethod
    def resize_to_cover(image, width, height):
        image_width, image_height = image.size
        scale = max(width / image_width, height / image_height)
        resized_width = max(1, int(image_width * scale))
        resized_height = max(1, int(image_height * scale))
        resized = image.resize((resized_width, resized_height), Image.LANCZOS)

        left = max(0, (resized_width - width) // 2)
        top = max(0, (resized_height - height) // 2)
        return resized.crop((left, top, left + width, top + height))


class BeautifulApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Secure File System")
        self.geometry("980x700")
        self.minsize(920, 660)
        self.configure(fg_color="#eef2f7")

        self.current_mode = "encrypt"
        self.is_animating = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.build_header()
        self.build_background()
        self.build_content()
        self.update_tab_visuals()

    def build_background(self):
        image_path = self.find_background_image()
        if image_path:
            try:
                self.background = ImageBackground(self, image_path)
            except Exception:
                self.background = BottomBackground(self)
        else:
            self.background = BottomBackground(self)
        self.background.place(x=0, y=112, relwidth=1, relheight=1)

    @staticmethod
    def find_background_image():
        for image_path in BACKGROUND_IMAGE_CANDIDATES:
            if os.path.exists(image_path):
                return image_path
        return None

    def build_header(self):
        header = ctk.CTkFrame(self, fg_color="#132238", corner_radius=0, height=112)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        title_area = ctk.CTkFrame(header, fg_color="transparent")
        title_area.grid(row=0, column=0, padx=32, pady=22, sticky="w")

        ctk.CTkLabel(
            title_area,
            text="SECURE FILE SYSTEM",
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color="#ffffff",
        ).pack(anchor="w")

        self.tab_frame = ctk.CTkFrame(header, fg_color="#22344f", corner_radius=8)
        self.tab_frame.grid(row=0, column=1, padx=32, pady=30, sticky="e")

        self.btn_encrypt = ctk.CTkButton(
            self.tab_frame,
            text="Mã hóa",
            width=118,
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self.switch_tab("encrypt"),
        )
        self.btn_encrypt.grid(row=0, column=0, padx=5, pady=5)

        self.btn_decrypt = ctk.CTkButton(
            self.tab_frame,
            text="Giải mã",
            width=118,
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=lambda: self.switch_tab("decrypt"),
        )
        self.btn_decrypt.grid(row=0, column=1, padx=(0, 5), pady=5)

    def build_content(self):
        shell = ctk.CTkFrame(self, fg_color="transparent")
        shell.grid(row=1, column=0, padx=54, pady=24, sticky="nsew")
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.card = ctk.CTkFrame(
            shell,
            fg_color="#ffffff",
            border_color="#d8e0ea",
            border_width=1,
            corner_radius=8,
        )
        self.card.grid(row=0, column=0, sticky="nsew")
        self.card.grid_columnconfigure(0, weight=1)
        self.card.grid_rowconfigure(1, weight=1)

        self.form_title = ctk.CTkLabel(
            self.card,
            text="Mã hóa file",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#182235",
        )
        self.form_title.grid(row=0, column=0, padx=28, pady=(22, 4), sticky="w")

        self.slider_frame = ctk.CTkFrame(self.card, fg_color="transparent")
        self.slider_frame.grid(row=1, column=0, padx=28, pady=(4, 22), sticky="nsew")
        self.slider_frame.grid_columnconfigure(0, weight=1)
        self.slider_frame.grid_rowconfigure(0, weight=1)

        self.form_encrypt = self.create_encrypt_form(self.slider_frame)
        self.form_decrypt = self.create_decrypt_form(self.slider_frame)
        self.form_encrypt.grid(row=0, column=0, sticky="nsew")
        self.form_decrypt.grid(row=0, column=0, sticky="nsew")

        status_frame = ctk.CTkFrame(self.card, fg_color="transparent")
        status_frame.grid(row=2, column=0, padx=28, pady=(0, 22), sticky="ew")
        status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Sẵn sàng",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#475467",
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        self.status_progress_bar = ctk.CTkProgressBar(
            status_frame,
            height=8,
            fg_color="#e4e7ec",
            progress_color="#176b87",
        )
        self.status_progress_bar.grid(row=1, column=0, pady=(8, 0), sticky="ew")
        self.status_progress_bar.set(0)

    def create_encrypt_form(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_columnconfigure(1, weight=1)

        self.enc_input = self.add_file_row(frame, 0, "File cần mã hóa", "Chọn file...", lambda: self.browse(self.enc_input, True))
        self.enc_output = self.add_file_row(frame, 1, "Nơi lưu kết quả", "Chọn nơi lưu file mã hóa", lambda: self.browse_save(self.enc_output, True))

        self.enc_pass = self.add_password_row(frame, 2, "Mật khẩu", "Nhập mật khẩu")
        self.enc_pass.bind("<KeyRelease>", self.check_strength)
        self.enc_conf = self.add_password_row(frame, 3, "Nhập lại mật khẩu", "Xác nhận mật khẩu")

        ctk.CTkLabel(
            frame,
            text="Độ mạnh",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#344054",
        ).grid(row=4, column=0, padx=(0, 18), pady=(16, 0), sticky="w")

        strength_holder = ctk.CTkFrame(frame, fg_color="transparent")
        strength_holder.grid(row=4, column=1, pady=(16, 0), sticky="ew")
        strength_holder.grid_columnconfigure(0, weight=1)

        self.progress_strength = ctk.CTkProgressBar(strength_holder, height=8, fg_color="#e4e7ec")
        self.progress_strength.grid(row=0, column=0, sticky="ew")
        self.progress_strength.set(0)

        self.lbl_strength_text = ctk.CTkLabel(
            strength_holder,
            text="Chưa nhập",
            width=90,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#667085",
        )
        self.lbl_strength_text.grid(row=0, column=1, padx=(14, 0), sticky="e")

        self.btn_run_enc = ctk.CTkButton(
            frame,
            text="Thực hiện mã hóa",
            height=50,
            corner_radius=8,
            fg_color="#176b87",
            hover_color="#10546b",
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.run_encrypt,
        )
        self.btn_run_enc.grid(row=5, column=0, columnspan=2, pady=(24, 10), sticky="ew")

        return frame

    def create_decrypt_form(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_columnconfigure(1, weight=1)

        self.dec_input = self.add_file_row(frame, 0, "File cần giải mã", "Chọn file .enc...", lambda: self.browse(self.dec_input, False))
        self.dec_output = self.add_file_row(frame, 1, "Nơi lưu kết quả", "Lưu file đã giải mã tại...", lambda: self.browse_save(self.dec_output, False))
        self.dec_pass = self.add_password_row(frame, 2, "Mật khẩu giải mã", "Nhập mật khẩu")

        self.btn_run_dec = ctk.CTkButton(
            frame,
            text="Thực hiện giải mã",
            height=50,
            corner_radius=8,
            fg_color="#5b5fc7",
            hover_color="#474bb0",
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.run_decrypt,
        )
        self.btn_run_dec.grid(row=3, column=0, columnspan=2, pady=(24, 10), sticky="ew")

        return frame

    def add_file_row(self, parent, row, label, placeholder, command):
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#344054",
        ).grid(row=row, column=0, padx=(0, 18), pady=(14, 0), sticky="w")

        holder = ctk.CTkFrame(parent, fg_color="transparent")
        holder.grid(row=row, column=1, pady=(14, 0), sticky="ew")
        holder.grid_columnconfigure(0, weight=1)

        entry = ctk.CTkEntry(
            holder,
            placeholder_text=placeholder,
            height=44,
            corner_radius=8,
            border_width=1,
            border_color="#cfd8e3",
            fg_color="#fbfcfe",
            text_color="#101828",
        )
        entry.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            holder,
            text="Chọn",
            width=82,
            height=44,
            corner_radius=8,
            fg_color="#25364d",
            hover_color="#172033",
            command=command,
        ).grid(row=0, column=1, padx=(10, 0))

        return entry

    def add_password_row(self, parent, row, label, placeholder):
        ctk.CTkLabel(
            parent,
            text=label,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#344054",
        ).grid(row=row, column=0, padx=(0, 18), pady=(14, 0), sticky="w")

        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            show="*",
            height=44,
            corner_radius=8,
            border_width=1,
            border_color="#cfd8e3",
            fg_color="#fbfcfe",
            text_color="#101828",
        )
        entry.grid(row=row, column=1, pady=(14, 0), sticky="ew")
        return entry

    def switch_tab(self, target_mode):
        if self.is_animating:
            return
        if self.current_mode == target_mode:
            return

        self.current_mode = target_mode
        self.update_tab_visuals()

    def update_tab_visuals(self):
        is_encrypt = self.current_mode == "encrypt"
        accent_color = "#176b87" if is_encrypt else "#5b5fc7"

        self.btn_encrypt.configure(
            fg_color="#ffffff" if is_encrypt else "#22344f",
            hover_color="#ffffff" if is_encrypt else "#2d405c",
            text_color="#132238" if is_encrypt else "#c9d4e3",
        )
        self.btn_decrypt.configure(
            fg_color="#ffffff" if not is_encrypt else "#27335f",
            hover_color="#ffffff" if not is_encrypt else "#334078",
            text_color="#132238" if not is_encrypt else "#c9d4e3",
        )

        self.form_title.configure(
            text="Mã hóa file" if is_encrypt else "Giải mã file",
            text_color=accent_color,
        )
        self.status_progress_bar.configure(progress_color=accent_color)

        if is_encrypt:
            self.form_encrypt.tkraise()
        else:
            self.form_decrypt.tkraise()

        self.set_status("Sẵn sàng", 0)

    def check_strength(self, event=None):
        pwd = self.enc_pass.get()
        if not pwd:
            self.progress_strength.set(0)
            self.lbl_strength_text.configure(text="Chưa nhập", text_color="#667085")
            self.progress_strength.configure(progress_color="#d0d5dd")
            return

        score = 0
        if len(pwd) >= 8:
            score += 1
        if re.search(r"[A-Z]", pwd):
            score += 1
        if re.search(r"[a-z]", pwd):
            score += 1
        if re.search(r"\d", pwd):
            score += 1
        if re.search(r"[!@#$%^&*(),.?\":{}|<>]", pwd):
            score += 1

        if score < 2:
            self.lbl_strength_text.configure(text="Yếu", text_color="#d92d20")
            self.progress_strength.configure(progress_color="#d92d20")
            self.progress_strength.set(0.25)
        elif score < 3:
            self.lbl_strength_text.configure(text="Trung bình", text_color="#dc6803")
            self.progress_strength.configure(progress_color="#dc6803")
            self.progress_strength.set(0.50)
        elif score < 4:
            self.lbl_strength_text.configure(text="Khá", text_color="#176b87")
            self.progress_strength.configure(progress_color="#176b87")
            self.progress_strength.set(0.75)
        else:
            self.lbl_strength_text.configure(text="Mạnh", text_color="#039855")
            self.progress_strength.configure(progress_color="#039855")
            self.progress_strength.set(1.0)

    def browse(self, entry, is_encrypt):
        path = filedialog.askopenfilename()
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)
            if is_encrypt:
                self.enc_output.delete(0, "end")
                self.enc_output.insert(0, path + ".enc")
            elif path.endswith(".enc"):
                self.dec_output.delete(0, "end")
                self.dec_output.insert(0, path[:-4])

    def browse_save(self, entry, is_encrypt):
        input_path = self.enc_input.get() if is_encrypt else self.dec_input.get()
        if not input_path:
            return messagebox.showerror("Lỗi", "Vui lòng chọn file nguồn trước")

        initial_dir = os.path.dirname(input_path) or os.getcwd()
        folder = filedialog.askdirectory(
            title="Chọn thư mục hoặc ổ đĩa lưu kết quả",
            initialdir=initial_dir,
            mustexist=True,
        )
        if not folder:
            return

        filename = os.path.basename(input_path)
        if is_encrypt:
            output_path = os.path.join(folder, filename + ".enc")
        else:
            if filename.lower().endswith(".enc"):
                filename = filename[:-4]
            else:
                filename = "decrypted_" + filename
            output_path = os.path.join(folder, filename)

        entry.delete(0, "end")
        entry.insert(0, output_path)

    def run_encrypt(self):
        inp = self.enc_input.get()
        out = self.enc_output.get()
        pwd = self.enc_pass.get()
        conf = self.enc_conf.get()

        if not all([inp, out, pwd]):
            return messagebox.showerror("Lỗi", "Vui lòng điền đủ thông tin")
        if pwd != conf:
            return messagebox.showerror("Lỗi", "Mật khẩu xác nhận không khớp")

        self.btn_run_enc.configure(state="disabled", text="Đang mã hóa...")
        self.btn_encrypt.configure(state="disabled")
        self.btn_decrypt.configure(state="disabled")
        self.set_status("Đang mã hóa", 0.2)
        threading.Thread(target=self.process, args=(True, inp, out, pwd), daemon=True).start()

    def run_decrypt(self):
        inp = self.dec_input.get()
        out = self.dec_output.get()
        pwd = self.dec_pass.get()

        if not all([inp, out, pwd]):
            return messagebox.showerror("Lỗi", "Vui lòng điền đủ thông tin")

        self.btn_run_dec.configure(state="disabled", text="Đang giải mã...")
        self.btn_encrypt.configure(state="disabled")
        self.btn_decrypt.configure(state="disabled")
        self.set_status("Đang giải mã", 0.2)
        threading.Thread(target=self.process, args=(False, inp, out, pwd), daemon=True).start()

    def process(self, is_encrypt, inp, out, pwd):
        try:
            if is_encrypt:
                encrypt_file(inp, out, pwd, self.thread_progress)
                msg = "Đã mã hóa thành công!"
            else:
                decrypt_file(inp, out, pwd, self.thread_progress)
                msg = "Đã giải mã thành công!"
            self.after(0, lambda: (self.finish(True, msg, is_encrypt), self.clear_form(is_encrypt)))
        except Exception as e:
            self.after(0, lambda: self.finish(False, str(e), is_encrypt))

    def thread_progress(self, value):
        self.after(0, lambda: self.set_status("Đang xử lý", value / 100))

    def finish(self, success, msg, is_encrypt):
        btn = self.btn_run_enc if is_encrypt else self.btn_run_dec
        orig_text = "Thực hiện mã hóa" if is_encrypt else "Thực hiện giải mã"
        btn.configure(state="normal", text=orig_text)
        self.btn_encrypt.configure(state="normal")
        self.btn_decrypt.configure(state="normal")

        if success:
            self.set_status("Hoàn tất", 1)
            messagebox.showinfo("Thành công", msg)
        else:
            self.set_status("Có lỗi xảy ra", 0)
            messagebox.showerror("Lỗi", msg)

    def clear_form(self, is_encrypt):
        if is_encrypt:
            fields = (self.enc_input, self.enc_output, self.enc_pass, self.enc_conf)
            for field in fields:
                field.delete(0, "end")
            self.check_strength()
            return

        fields = (self.dec_input, self.dec_output, self.dec_pass)
        for field in fields:
            field.delete(0, "end")

    def set_status(self, text, progress):
        self.status_text = text
        self.status_progress = progress
        if hasattr(self, "status_label"):
            self.status_label.configure(text=text)
        if hasattr(self, "status_progress_bar"):
            self.status_progress_bar.set(max(0, min(progress, 1)))


def run_gui():
    app = BeautifulApp()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
