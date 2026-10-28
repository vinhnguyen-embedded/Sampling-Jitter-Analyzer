# ============================================================
# app.py
# Sampling Jitter Analysis - Desktop Application
# Flow: Home -> Input -> Result
# ============================================================

import sys
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import numpy as np

import matplotlib
matplotlib.use("TkAgg")

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from src import (
    apply_jitter_to_sine,
    calculate_theoretical_jitter_snr,
    calculate_snr,
    generate_sigma_values,
    sweep_sine_snr,
    load_audio,
    get_audio_info,
    apply_jitter_to_audio,
    sweep_audio_snr,
    save_audio,
)

PROJECT_ROOT = Path(__file__).resolve().parent
LOGO_PATH = PROJECT_ROOT / "logo_bachkhoa.png"
OUTPUT_AUDIO_DIR = PROJECT_ROOT / "outputs" / "audio"
OUTPUT_AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def seconds_to_readable(value):
    if value == 0:
        return "0 s"
    if value < 1e-9:
        return f"{value * 1e12:.3f} ps"
    if value < 1e-6:
        return f"{value * 1e9:.3f} ns"
    if value < 1e-3:
        return f"{value * 1e6:.3f} us"
    return f"{value:.6e} s"


def audio_for_display(audio):
    if audio.ndim == 1:
        return audio
    return np.mean(audio, axis=1)


class ScrollableFrame(tk.Frame):
    """Khung có thanh cuộn dọc cho trang kết quả."""

    def __init__(self, parent, bg="#F3F6FA"):
        super().__init__(parent, bg=bg)

        self.canvas = tk.Canvas(
            self,
            bg=bg,
            highlightthickness=0,
            borderwidth=0,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.inner = tk.Frame(
            self.canvas,
            bg=bg,
        )

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=self.inner,
            anchor="nw",
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True,
        )

        self.scrollbar.pack(
            side="right",
            fill="y",
        )

        self.inner.bind(
            "<Configure>",
            self._update_scrollregion,
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_inner,
        )

        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )

    def _update_scrollregion(self, event=None):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def _resize_inner(self, event):
        self.canvas.itemconfigure(
            self.window_id,
            width=event.width,
        )

    def _on_mousewheel(self, event):
        # Chỉ cuộn nếu widget hiện đang được map
        if self.winfo_ismapped():
            self.canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units",
            )

    def scroll_to_top(self):
        self.canvas.yview_moveto(0)


class SamplingJitterApp(tk.Tk):

    BLUE_DARK = "#004A80"
    BLUE = "#0067B1"
    BLUE_HOVER = "#005995"
    BLUE_LIGHT = "#EAF4FF"

    GREEN = "#14945E"
    GREEN_DARK = "#10784D"
    GREEN_LIGHT = "#EBF8F2"

    BG = "#F3F6FA"
    WHITE = "#FFFFFF"

    TEXT = "#16324F"
    TEXT_LIGHT = "#64748B"

    BORDER = "#D8E2EC"
    RED = "#D64545"
    RED_DARK = "#B93636"

    def __init__(self):
        super().__init__()

        self.title("Sampling Jitter Analysis")
        self.geometry("1450x900")
        self.minsize(1150, 720)
        self.configure(bg=self.BG)

        try:
            self.state("zoomed")
        except tk.TclError:
            pass

        self.logo_photo = None

        # Audio state
        self.audio_path = None
        self.audio_data = None
        self.audio_fs = None
        self.audio_jittered = None
        self.audio_process = None
        self.jittered_output_path = OUTPUT_AUDIO_DIR / "jittered_audio.wav"

        # Last simulation data
        self.sine_result_data = None
        self.audio_result_data = None

        self.setup_styles()
        self.build_header()

        self.content = tk.Frame(self, bg=self.BG)
        self.content.pack(fill="both", expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Pages
        self.home_page = tk.Frame(self.content, bg=self.BG)
        self.sine_input_page = tk.Frame(self.content, bg=self.BG)
        self.sine_result_page = tk.Frame(self.content, bg=self.BG)
        self.audio_input_page = tk.Frame(self.content, bg=self.BG)
        self.audio_result_page = tk.Frame(self.content, bg=self.BG)

        for page in (
            self.home_page,
            self.sine_input_page,
            self.sine_result_page,
            self.audio_input_page,
            self.audio_result_page,
        ):
            page.grid(row=0, column=0, sticky="nsew")

        self.build_home()
        self.build_sine_input_page()
        self.build_audio_input_page()

        self.show_page(self.home_page)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ========================================================
    # STYLE / COMMON UI
    # ========================================================

    def setup_styles(self):
        self.style = ttk.Style(self)

        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.style.configure(
            "App.TEntry",
            font=("Segoe UI", 11),
            padding=8,
        )

    def make_button(
        self,
        parent,
        text,
        command,
        bg=None,
        hover=None,
        fg="white",
        padx=18,
        pady=9,
        state="normal",
    ):
        if bg is None:
            bg = self.BLUE
        if hover is None:
            hover = self.BLUE_HOVER

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            disabledforeground="#C5CFDA",
            borderwidth=0,
            cursor="hand2",
            font=("Segoe UI", 10, "bold"),
            padx=padx,
            pady=pady,
            state=state,
        )

    def create_card(self, parent, padx=20, pady=20):
        frame = tk.Frame(
            parent,
            bg=self.WHITE,
            highlightthickness=1,
            highlightbackground=self.BORDER,
        )
        return frame

    def clear_frame(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def show_page(self, page):
        page.tkraise()

        # Scroll result pages to top
        if page == self.sine_result_page and hasattr(self, "sine_result_scroll"):
            self.sine_result_scroll.scroll_to_top()

        if page == self.audio_result_page and hasattr(self, "audio_result_scroll"):
            self.audio_result_scroll.scroll_to_top()

    # ========================================================
    # HEADER
    # ========================================================

    def build_header(self):
        header = tk.Frame(
            self,
            bg=self.BLUE_DARK,
            height=115,
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        logo_frame = tk.Frame(
            header,
            bg=self.BLUE_DARK,
        )
        logo_frame.pack(
            side="left",
            padx=24,
            pady=12,
        )

        self.load_logo(logo_frame)

        title_frame = tk.Frame(
            header,
            bg=self.BLUE_DARK,
        )
        title_frame.pack(
            side="left",
            fill="y",
            pady=13,
        )

        tk.Label(
            title_frame,
            text="TRƯỜNG ĐẠI HỌC BÁCH KHOA",
            bg=self.BLUE_DARK,
            fg="white",
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")

        tk.Label(
            title_frame,
            text="Bài tập lớn môn Xử lý số tín hiệu",
            bg=self.BLUE_DARK,
            fg="#D4E9FA",
            font=("Segoe UI", 11),
        ).pack(
            anchor="w",
            pady=(8, 0),
        )

        tk.Label(
            title_frame,
            text="SAMPLING JITTER ANALYSIS",
            bg=self.BLUE_DARK,
            fg="#8ED1FF",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")

        group_frame = tk.Frame(
            header,
            bg=self.BLUE,
            padx=22,
            pady=10,
        )
        group_frame.pack(
            side="right",
            padx=25,
            pady=22,
        )

        tk.Label(
            group_frame,
            text="NHÓM 06",
            bg=self.BLUE,
            fg="white",
            font=("Segoe UI", 13, "bold"),
        ).pack()

        tk.Label(
            group_frame,
            text="DSP Project",
            bg=self.BLUE,
            fg="#D8EDFF",
            font=("Segoe UI", 9),
        ).pack(pady=(4, 0))

    def load_logo(self, parent):
        if PIL_AVAILABLE and LOGO_PATH.exists():
            try:
                image = Image.open(LOGO_PATH)
                image.thumbnail((82, 82))
                self.logo_photo = ImageTk.PhotoImage(image)

                tk.Label(
                    parent,
                    image=self.logo_photo,
                    bg=self.BLUE_DARK,
                ).pack()
                return

            except Exception:
                pass

        fallback = tk.Frame(
            parent,
            width=78,
            height=78,
            bg="white",
            highlightthickness=2,
            highlightbackground="#D4E9FA",
        )
        fallback.pack()
        fallback.pack_propagate(False)

        tk.Label(
            fallback,
            text="BK",
            bg="white",
            fg=self.BLUE_DARK,
            font=("Segoe UI", 22, "bold"),
        ).pack(expand=True)

    # ========================================================
    # HOME
    # ========================================================

    def build_home(self):
        outer = tk.Frame(
            self.home_page,
            bg=self.BG,
        )
        outer.pack(
            fill="both",
            expand=True,
            padx=40,
            pady=30,
        )

        intro = self.create_card(outer)
        intro.pack(
            fill="x",
            pady=(0, 20),
        )

        tk.Label(
            intro,
            text="Phân tích ảnh hưởng của Sampling Jitter",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 21, "bold"),
        ).pack(
            anchor="w",
            padx=28,
            pady=(24, 7),
        )

        tk.Label(
            intro,
            text=(
                "Khảo sát ảnh hưởng của biến động thời điểm lấy mẫu "
                "đến chất lượng tín hiệu sin và tín hiệu âm thanh."
            ),
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 11),
        ).pack(
            anchor="w",
            padx=28,
            pady=(0, 25),
        )

        body = tk.Frame(
            outer,
            bg=self.BG,
        )
        body.pack(
            fill="both",
            expand=True,
        )

        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # Function card
        function_card = self.create_card(body)
        function_card.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 15),
        )

        tk.Label(
            function_card,
            text="Chức năng chính",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 16, "bold"),
        ).pack(
            anchor="w",
            padx=25,
            pady=(25, 15),
        )

        self.build_home_function_row(
            function_card,
            number="01",
            title="Sine Simulation",
            description=(
                "Nhập f0, Fs, biên độ, thời lượng và sigma_t. "
                "Sau đó xem tín hiệu vào, tín hiệu sau jitter và SNR."
            ),
            accent=self.BLUE,
            background=self.BLUE_LIGHT,
            command=lambda: self.show_page(self.sine_input_page),
        )

        self.build_home_function_row(
            function_card,
            number="02",
            title="Audio Simulation",
            description=(
                "Chọn file WAV, nhập sigma_t. Sau mô phỏng có thể "
                "nghe trước / sau jitter và xem đồ thị SNR."
            ),
            accent=self.GREEN,
            background=self.GREEN_LIGHT,
            command=lambda: self.show_page(self.audio_input_page),
        )

        # Member card
        member_card = self.create_card(body)
        member_card.grid(
            row=0,
            column=1,
            sticky="nsew",
        )

        tk.Label(
            member_card,
            text="NHÓM 06",
            bg=self.WHITE,
            fg=self.BLUE,
            font=("Segoe UI", 11, "bold"),
        ).pack(
            anchor="w",
            padx=25,
            pady=(25, 5),
        )

        tk.Label(
            member_card,
            text="Thành viên nhóm",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 16, "bold"),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 20),
        )

        members = [
            "Nguyễn Quang Vinh",
            "Huỳnh Tấn Hòa",
            "Bùi Tấn Hợp",
            "Đoàn Thành Đạt",
        ]

        for index, member in enumerate(members, start=1):
            row = tk.Frame(
                member_card,
                bg=self.WHITE,
            )
            row.pack(
                fill="x",
                padx=25,
                pady=6,
            )

            tk.Label(
                row,
                text=f"{index:02d}",
                bg=self.BLUE_LIGHT,
                fg=self.BLUE,
                width=4,
                font=("Segoe UI", 9, "bold"),
            ).pack(side="left")

            tk.Label(
                row,
                text=member,
                bg=self.WHITE,
                fg=self.TEXT,
                font=("Segoe UI", 10, "bold"),
            ).pack(
                side="left",
                padx=12,
            )

        tk.Label(
            member_card,
            text="Bài tập lớn môn Xử lý số tín hiệu",
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
        ).pack(
            anchor="w",
            padx=25,
            pady=(25, 0),
        )

    def build_home_function_row(
        self,
        parent,
        number,
        title,
        description,
        accent,
        background,
        command,
    ):
        row = tk.Frame(
            parent,
            bg=background,
        )
        row.pack(
            fill="x",
            padx=25,
            pady=8,
        )

        number_box = tk.Frame(
            row,
            bg=accent,
            width=60,
        )
        number_box.pack(
            side="left",
            fill="y",
        )
        number_box.pack_propagate(False)

        tk.Label(
            number_box,
            text=number,
            bg=accent,
            fg="white",
            font=("Segoe UI", 14, "bold"),
        ).pack(expand=True)

        text_frame = tk.Frame(
            row,
            bg=background,
        )
        text_frame.pack(
            side="left",
            fill="both",
            expand=True,
            padx=18,
            pady=15,
        )

        tk.Label(
            text_frame,
            text=title,
            bg=background,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        tk.Label(
            text_frame,
            text=description,
            bg=background,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
            wraplength=600,
            justify="left",
        ).pack(
            anchor="w",
            pady=(5, 0),
        )

        self.make_button(
            row,
            text="Mở mô phỏng",
            command=command,
        ).pack(
            side="right",
            padx=18,
        )

    # ========================================================
    # PAGE HEADER
    # ========================================================

    def create_page_header(
        self,
        parent,
        title,
        subtitle,
        back_command,
        back_text="<  Trang chủ",
    ):
        header = self.create_card(parent)
        header.pack(
            fill="x",
            padx=20,
            pady=(18, 10),
        )

        self.make_button(
            header,
            text=back_text,
            command=back_command,
            bg=self.BLUE_DARK,
            hover=self.BLUE,
            padx=15,
            pady=8,
        ).pack(
            side="left",
            padx=15,
            pady=14,
        )

        text_frame = tk.Frame(
            header,
            bg=self.WHITE,
        )
        text_frame.pack(
            side="left",
            fill="x",
            expand=True,
            pady=12,
        )

        tk.Label(
            text_frame,
            text=title,
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        tk.Label(
            text_frame,
            text=subtitle,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
        ).pack(
            anchor="w",
            pady=(3, 0),
        )

    # ========================================================
    # SINE INPUT PAGE
    # ========================================================

    def build_sine_input_page(self):
        self.create_page_header(
            self.sine_input_page,
            "Sine Simulation",
            "Nhập thông số tín hiệu và Sampling Jitter trước khi mô phỏng.",
            back_command=lambda: self.show_page(self.home_page),
        )

        outer = tk.Frame(
            self.sine_input_page,
            bg=self.BG,
        )
        outer.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(5, 25),
        )

        card = self.create_card(outer)
        card.pack(
            fill="x",
            padx=70,
            pady=35,
        )

        tk.Label(
            card,
            text="Thông số mô phỏng",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 18, "bold"),
        ).pack(
            anchor="w",
            padx=35,
            pady=(30, 6),
        )

        tk.Label(
            card,
            text=(
                "Điền các thông số bên dưới. Khi bấm Mô phỏng, "
                "ứng dụng sẽ chuyển sang trang kết quả riêng."
            ),
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            padx=35,
            pady=(0, 25),
        )

        form = tk.Frame(
            card,
            bg=self.WHITE,
        )
        form.pack(
            fill="x",
            padx=35,
            pady=(0, 20),
        )

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        self.sine_frequency = tk.StringVar(value="1000")
        self.sine_fs = tk.StringVar(value="8000")
        self.sine_amplitude = tk.StringVar(value="1.0")
        self.sine_duration = tk.StringVar(value="0.01")
        self.sine_sigma_ns = tk.StringVar(value="100")

        fields = [
            ("Tần số tín hiệu f0 (Hz)", self.sine_frequency),
            ("Sampling rate Fs (Hz)", self.sine_fs),
            ("Amplitude", self.sine_amplitude),
            ("Duration (s)", self.sine_duration),
            ("Jitter sigma_t (ns)", self.sine_sigma_ns),
        ]

        for index, (label_text, variable) in enumerate(fields):
            row = index // 2
            column = index % 2

            field = tk.Frame(
                form,
                bg=self.WHITE,
            )
            field.grid(
                row=row,
                column=column,
                sticky="ew",
                padx=15,
                pady=12,
            )

            tk.Label(
                field,
                text=label_text,
                bg=self.WHITE,
                fg=self.TEXT,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w")

            ttk.Entry(
                field,
                textvariable=variable,
                style="App.TEntry",
            ).pack(
                fill="x",
                pady=(6, 0),
            )

        note = tk.Label(
            card,
            text="Lưu ý: cần thỏa điều kiện Nyquist f0 < Fs / 2.",
            bg=self.BLUE_LIGHT,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 10),
            anchor="w",
            padx=15,
            pady=10,
        )
        note.pack(
            fill="x",
            padx=50,
            pady=(5, 20),
        )

        button_row = tk.Frame(
            card,
            bg=self.WHITE,
        )
        button_row.pack(
            fill="x",
            padx=35,
            pady=(0, 30),
        )

        self.make_button(
            button_row,
            text="Mô phỏng và xem kết quả",
            command=self.run_sine_simulation,
            padx=26,
            pady=11,
        ).pack(side="right")

    # ========================================================
    # SINE SIMULATION + RESULT PAGE
    # ========================================================

    def run_sine_simulation(self):
        try:
            frequency = float(self.sine_frequency.get())
            fs = float(self.sine_fs.get())
            amplitude = float(self.sine_amplitude.get())
            duration = float(self.sine_duration.get())
            sigma_ns = float(self.sine_sigma_ns.get())

        except ValueError:
            messagebox.showerror(
                "Lỗi",
                "Các thông số phải là số.",
            )
            return

        if frequency <= 0:
            messagebox.showerror("Lỗi", "Tần số phải lớn hơn 0.")
            return

        if fs <= 0:
            messagebox.showerror("Lỗi", "Sampling rate phải lớn hơn 0.")
            return

        if frequency >= fs / 2:
            messagebox.showerror(
                "Nyquist Error",
                "Phải thỏa điều kiện f0 < Fs / 2.",
            )
            return

        if duration <= 0:
            messagebox.showerror("Lỗi", "Duration phải lớn hơn 0.")
            return

        if int(fs * duration) < 2:
            messagebox.showerror(
                "Lỗi",
                "Duration quá nhỏ so với Sampling rate.",
            )
            return

        if amplitude < 0:
            messagebox.showerror("Lỗi", "Amplitude không được âm.")
            return

        if sigma_ns < 0:
            messagebox.showerror(
                "Lỗi",
                "Sigma jitter không được âm.",
            )
            return

        sigma_t = sigma_ns * 1e-9

        self.config(cursor="watch")
        self.update_idletasks()

        try:
            result = apply_jitter_to_sine(
                frequency=frequency,
                fs=fs,
                duration=duration,
                sigma_t=sigma_t,
                amplitude=amplitude,
                random_seed=42,
            )

            ideal = result["sine_ideal"]
            jittered = result["sine_jittered"]
            time_axis = result["time_axis"]

            snr_sim, error = calculate_snr(
                ideal,
                jittered,
            )

            snr_theory = calculate_theoretical_jitter_snr(
                frequency=frequency,
                sigma_t=sigma_t,
            )

            sigma_max = max(
                1e-6,
                sigma_t * 10,
            )

            sigma_values = generate_sigma_values(
                sigma_min=1e-9,
                sigma_max=sigma_max,
                num_points=20,
                logarithmic=True,
            )

            sweep = sweep_sine_snr(
                frequency=frequency,
                fs=fs,
                duration=duration,
                sigma_values=sigma_values,
                amplitude=amplitude,
                random_seed=42,
            )

            self.sine_result_data = {
                "frequency": frequency,
                "fs": fs,
                "amplitude": amplitude,
                "duration": duration,
                "sigma_ns": sigma_ns,
                "sigma_t": sigma_t,
                "time_axis": time_axis,
                "ideal": ideal,
                "jittered": jittered,
                "snr_sim": snr_sim,
                "snr_theory": snr_theory,
                "error": error,
                "sweep": sweep,
            }

            self.build_sine_result_page()
            self.show_page(self.sine_result_page)

        except Exception as error:
            messagebox.showerror(
                "Simulation Error",
                str(error),
            )

        finally:
            self.config(cursor="")

    def build_sine_result_page(self):
        self.clear_frame(self.sine_result_page)

        self.create_page_header(
            self.sine_result_page,
            "Kết quả mô phỏng Sine",
            "Kết quả được tách riêng để các đồ thị có đủ không gian hiển thị.",
            back_command=lambda: self.show_page(self.sine_input_page),
            back_text="<  Thông số",
        )

        self.sine_result_scroll = ScrollableFrame(
            self.sine_result_page,
            bg=self.BG,
        )
        self.sine_result_scroll.pack(
            fill="both",
            expand=True,
        )

        body = self.sine_result_scroll.inner

        data = self.sine_result_data

        # Summary
        summary = self.create_card(body)
        summary.pack(
            fill="x",
            padx=30,
            pady=(12, 12),
        )

        top = tk.Frame(summary, bg=self.WHITE)
        top.pack(
            fill="x",
            padx=25,
            pady=(20, 12),
        )

        tk.Label(
            top,
            text="Tổng quan kết quả",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        self.make_button(
            top,
            text="Chạy lại",
            command=lambda: self.show_page(self.sine_input_page),
            bg=self.BLUE_DARK,
            hover=self.BLUE,
        ).pack(side="right")

        parameter_text = (
            f"f0 = {data['frequency']:.3f} Hz     |     "
            f"Fs = {data['fs']:.3f} Hz     |     "
            f"A = {data['amplitude']:.3f}     |     "
            f"Duration = {data['duration']:.4f} s     |     "
            f"sigma_t = {data['sigma_ns']:.3f} ns"
        )

        tk.Label(
            summary,
            text=parameter_text,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 18),
        )

        metrics = tk.Frame(
            summary,
            bg=self.WHITE,
        )
        metrics.pack(
            fill="x",
            padx=20,
            pady=(0, 20),
        )

        for column in range(3):
            metrics.grid_columnconfigure(column, weight=1)

        snr_sim_text = (
            "∞ dB"
            if np.isinf(data["snr_sim"])
            else f"{data['snr_sim']:.2f} dB"
        )

        snr_theory_text = (
            "∞ dB"
            if np.isinf(data["snr_theory"])
            else f"{data['snr_theory']:.2f} dB"
        )

        self.create_metric_card(
            metrics,
            0,
            "SNR mô phỏng",
            snr_sim_text,
        )

        self.create_metric_card(
            metrics,
            1,
            "SNR lý thuyết",
            snr_theory_text,
        )

        self.create_metric_card(
            metrics,
            2,
            "Max |error|",
            f"{np.max(np.abs(data['error'])):.6f}",
        )

        # Plots
        display_duration = min(
            5 / data["frequency"],
            data["time_axis"][-1],
        )

        mask = data["time_axis"] <= display_duration

        self.add_result_plot(
            body,
            title="1. Tín hiệu đầu vào lý tưởng",
            description=(
                "Tín hiệu sin lý tưởng tại các thời điểm lấy mẫu "
                "không có sai lệch jitter."
            ),
            plotter=lambda ax: self.plot_sine_input(
                ax,
                data["time_axis"][mask],
                data["ideal"][mask],
            ),
        )

        self.add_result_plot(
            body,
            title="2. Tín hiệu đầu ra sau Sampling Jitter",
            description=(
                "Tín hiệu sin sau khi các thời điểm lấy mẫu bị "
                "dịch bởi Gaussian timing jitter."
            ),
            plotter=lambda ax: self.plot_sine_output(
                ax,
                data["time_axis"][mask],
                data["jittered"][mask],
            ),
        )

        self.add_result_plot(
            body,
            title="3. Đồ thị suy giảm SNR theo Sampling Jitter",
            description=(
                "So sánh kết quả mô phỏng với công thức SNR jitter lý thuyết."
            ),
            plotter=lambda ax: self.plot_sine_snr(
                ax,
                data["sweep"],
                data["sigma_ns"],
                data["snr_sim"],
            ),
        )

        bottom = tk.Frame(
            body,
            bg=self.BG,
            height=25,
        )
        bottom.pack(fill="x")

    def plot_sine_input(self, ax, time_axis, signal):
        ax.plot(
            time_axis,
            signal,
            linewidth=2,
            label="Ideal input",
        )
        ax.set_title("Ideal Input Sine Signal")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    def plot_sine_output(self, ax, time_axis, signal):
        ax.plot(
            time_axis,
            signal,
            linewidth=2,
            label="Jittered output",
        )
        ax.set_title("Output Signal after Sampling Jitter")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    def plot_sine_snr(self, ax, sweep, current_sigma_ns, current_snr):
        sigma_ns_values = sweep["sigma_values"] * 1e9

        ax.semilogx(
            sigma_ns_values,
            sweep["snr_simulated"],
            marker="o",
            linewidth=2,
            label="Simulation",
        )

        ax.semilogx(
            sigma_ns_values,
            sweep["snr_theoretical"],
            linestyle="--",
            linewidth=2,
            label="Theory",
        )

        if current_sigma_ns > 0:
            ax.axvline(
                current_sigma_ns,
                linestyle=":",
                alpha=0.7,
                label="Current sigma_t",
            )

            if not np.isinf(current_snr):
                ax.scatter(
                    [current_sigma_ns],
                    [current_snr],
                    s=55,
                    zorder=5,
                )

        ax.set_title("SNR Degradation vs Sampling Jitter")
        ax.set_xlabel("sigma_t (ns)")
        ax.set_ylabel("SNR (dB)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend()

    # ========================================================
    # AUDIO INPUT PAGE
    # ========================================================

    def build_audio_input_page(self):
        self.create_page_header(
            self.audio_input_page,
            "Audio Simulation",
            "Chọn file WAV và nhập Sampling Jitter trước khi mô phỏng.",
            back_command=lambda: self.show_page(self.home_page),
        )

        outer = tk.Frame(
            self.audio_input_page,
            bg=self.BG,
        )
        outer.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(5, 25),
        )

        card = self.create_card(outer)
        card.pack(
            fill="x",
            padx=70,
            pady=35,
        )

        tk.Label(
            card,
            text="Thiết lập Audio",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 18, "bold"),
        ).pack(
            anchor="w",
            padx=35,
            pady=(30, 6),
        )

        tk.Label(
            card,
            text=(
                "Chọn một file WAV, nhập sigma_t và bấm Mô phỏng. "
                "Trang kết quả sẽ mở riêng sau khi xử lý hoàn tất."
            ),
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            padx=35,
            pady=(0, 25),
        )

        # File selector
        file_box = tk.Frame(
            card,
            bg=self.BLUE_LIGHT,
        )
        file_box.pack(
            fill="x",
            padx=35,
            pady=(0, 18),
        )

        self.make_button(
            file_box,
            text="Chọn file WAV",
            command=self.choose_audio_file,
        ).pack(
            side="left",
            padx=15,
            pady=15,
        )

        self.audio_filename_var = tk.StringVar(
            value="Chưa chọn file WAV"
        )

        tk.Label(
            file_box,
            textvariable=self.audio_filename_var,
            bg=self.BLUE_LIGHT,
            fg=self.TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(
            side="left",
            padx=8,
        )

        self.audio_info_var = tk.StringVar(
            value=(
                "Sampling rate: --     Duration: --     "
                "Samples: --     Channels: --"
            )
        )

        tk.Label(
            card,
            textvariable=self.audio_info_var,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(
            fill="x",
            padx=35,
            pady=(0, 25),
        )

        # Sigma
        sigma_box = tk.Frame(
            card,
            bg=self.WHITE,
        )
        sigma_box.pack(
            fill="x",
            padx=35,
            pady=(0, 15),
        )

        tk.Label(
            sigma_box,
            text="Jitter sigma_t (ns)",
            bg=self.WHITE,
            fg=self.TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.audio_sigma_ns = tk.StringVar(value="100")

        ttk.Entry(
            sigma_box,
            textvariable=self.audio_sigma_ns,
            style="App.TEntry",
        ).pack(
            fill="x",
            pady=(6, 0),
        )

        self.audio_input_status_var = tk.StringVar(value="")

        tk.Label(
            card,
            textvariable=self.audio_input_status_var,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
        ).pack(
            anchor="w",
            padx=35,
            pady=(0, 18),
        )

        button_row = tk.Frame(
            card,
            bg=self.WHITE,
        )
        button_row.pack(
            fill="x",
            padx=35,
            pady=(0, 30),
        )

        self.play_original_input_button = self.make_button(
            button_row,
            text="▶ Nghe Audio gốc",
            command=self.play_original_audio,
            bg=self.GREEN,
            hover=self.GREEN_DARK,
            state="disabled",
        )
        self.play_original_input_button.pack(
            side="left",
        )

        self.make_button(
            button_row,
            text="■ Dừng",
            command=self.stop_audio,
            bg=self.RED,
            hover=self.RED_DARK,
        ).pack(
            side="left",
            padx=10,
        )

        self.make_button(
            button_row,
            text="Mô phỏng và xem kết quả",
            command=self.run_audio_simulation,
            padx=26,
            pady=11,
        ).pack(side="right")

    # ========================================================
    # AUDIO CHOOSE + SIMULATION
    # ========================================================

    def choose_audio_file(self):
        file_path = filedialog.askopenfilename(
            title="Chọn file WAV",
            filetypes=[
                ("WAV Audio", "*.wav"),
            ],
        )

        if not file_path:
            return

        try:
            self.stop_audio()

            fs, audio = load_audio(
                file_path,
                mono=False,
            )

            info = get_audio_info(
                audio,
                fs,
            )

            self.audio_path = Path(file_path)
            self.audio_fs = fs
            self.audio_data = audio
            self.audio_jittered = None

            self.audio_filename_var.set(
                self.audio_path.name
            )

            self.audio_info_var.set(
                f"Sampling rate: {info['sample_rate']} Hz       "
                f"Duration: {info['duration']:.2f} s       "
                f"Samples: {info['num_samples']:,}       "
                f"Channels: {info['channels']}"
            )

            self.play_original_input_button.config(
                state="normal"
            )

            self.audio_input_status_var.set(
                "Đã tải file WAV thành công."
            )

        except Exception as error:
            messagebox.showerror(
                "Audio Error",
                str(error),
            )

    def run_audio_simulation(self):
        if self.audio_data is None:
            messagebox.showwarning(
                "Chưa có Audio",
                "Hãy chọn file WAV trước.",
            )
            return

        try:
            sigma_ns = float(
                self.audio_sigma_ns.get()
            )

        except ValueError:
            messagebox.showerror(
                "Lỗi",
                "Sigma jitter phải là số.",
            )
            return

        if sigma_ns < 0:
            messagebox.showerror(
                "Lỗi",
                "Sigma jitter không được âm.",
            )
            return

        sigma_t = sigma_ns * 1e-9
        Ts = 1 / self.audio_fs

        if sigma_t > 0.1 * Ts:
            answer = messagebox.askyesno(
                "Jitter lớn",
                (
                    "Sigma jitter đang lớn hơn 10% chu kỳ lấy mẫu.\n\n"
                    "Giá trị này chủ yếu phù hợp để minh họa.\n\n"
                    "Bạn có muốn tiếp tục?"
                ),
            )

            if not answer:
                return

        self.stop_audio()
        self.audio_input_status_var.set(
            "Đang mô phỏng và tính đồ thị SNR..."
        )

        self.config(cursor="watch")
        self.update_idletasks()

        try:
            result = apply_jitter_to_audio(
                audio=self.audio_data,
                fs=self.audio_fs,
                sigma_t=sigma_t,
                random_seed=42,
            )

            ideal = result["audio_ideal"]
            jittered = result["audio_jittered"]
            jitter = result["jitter"]

            self.audio_jittered = jittered

            snr_db, error = calculate_snr(
                ideal,
                jittered,
            )

            measured_sigma = np.std(jitter)

            save_audio(
                self.jittered_output_path,
                jittered,
                self.audio_fs,
            )

            sigma_max = max(
                1e-6,
                sigma_t * 10,
            )

            sigma_values = generate_sigma_values(
                sigma_min=1e-9,
                sigma_max=sigma_max,
                num_points=15,
                logarithmic=True,
            )

            sweep = sweep_audio_snr(
                audio=self.audio_data,
                fs=self.audio_fs,
                sigma_values=sigma_values,
                random_seed=42,
            )

            self.audio_result_data = {
                "audio_path": self.audio_path,
                "fs": self.audio_fs,
                "ideal": ideal,
                "jittered": jittered,
                "sigma_ns": sigma_ns,
                "sigma_t": sigma_t,
                "measured_sigma": measured_sigma,
                "snr_db": snr_db,
                "error": error,
                "sweep": sweep,
            }

            self.audio_input_status_var.set(
                "Mô phỏng hoàn thành."
            )

            self.build_audio_result_page()
            self.show_page(self.audio_result_page)

        except Exception as error:
            messagebox.showerror(
                "Simulation Error",
                str(error),
            )

            self.audio_input_status_var.set(
                "Mô phỏng thất bại."
            )

        finally:
            self.config(cursor="")

    # ========================================================
    # AUDIO RESULT PAGE
    # ========================================================

    def build_audio_result_page(self):
        self.clear_frame(self.audio_result_page)

        self.create_page_header(
            self.audio_result_page,
            "Kết quả mô phỏng Audio",
            "Nghe trước / sau jitter và xem từng đồ thị trong khung lớn riêng.",
            back_command=lambda: self.show_page(self.audio_input_page),
            back_text="<  Thông số",
        )

        self.audio_result_scroll = ScrollableFrame(
            self.audio_result_page,
            bg=self.BG,
        )
        self.audio_result_scroll.pack(
            fill="both",
            expand=True,
        )

        body = self.audio_result_scroll.inner
        data = self.audio_result_data

        # Summary
        summary = self.create_card(body)
        summary.pack(
            fill="x",
            padx=30,
            pady=(12, 12),
        )

        top = tk.Frame(
            summary,
            bg=self.WHITE,
        )
        top.pack(
            fill="x",
            padx=25,
            pady=(20, 10),
        )

        tk.Label(
            top,
            text="Tổng quan kết quả",
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        self.make_button(
            top,
            text="Chạy lại",
            command=lambda: self.show_page(self.audio_input_page),
            bg=self.BLUE_DARK,
            hover=self.BLUE,
        ).pack(side="right")

        file_text = (
            f"File: {data['audio_path'].name}     |     "
            f"Fs = {data['fs']} Hz     |     "
            f"sigma_t = {data['sigma_ns']:.3f} ns"
        )

        tk.Label(
            summary,
            text=file_text,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 15),
        )

        metrics = tk.Frame(
            summary,
            bg=self.WHITE,
        )
        metrics.pack(
            fill="x",
            padx=20,
            pady=(0, 14),
        )

        for column in range(3):
            metrics.grid_columnconfigure(column, weight=1)

        snr_text = (
            "∞ dB"
            if np.isinf(data["snr_db"])
            else f"{data['snr_db']:.2f} dB"
        )

        self.create_metric_card(
            metrics,
            0,
            "SNR",
            snr_text,
        )

        self.create_metric_card(
            metrics,
            1,
            "Measured sigma_t",
            seconds_to_readable(data["measured_sigma"]),
        )

        self.create_metric_card(
            metrics,
            2,
            "Max |error|",
            f"{np.max(np.abs(data['error'])):.6f}",
        )

        # Audio controls
        audio_controls = tk.Frame(
            summary,
            bg=self.WHITE,
        )
        audio_controls.pack(
            fill="x",
            padx=25,
            pady=(0, 20),
        )

        self.make_button(
            audio_controls,
            text="▶ Audio gốc",
            command=self.play_original_audio,
            bg=self.GREEN,
            hover=self.GREEN_DARK,
        ).pack(
            side="left",
            padx=(0, 8),
        )

        self.make_button(
            audio_controls,
            text="▶ Audio sau Jitter",
            command=self.play_jittered_audio,
            bg=self.GREEN,
            hover=self.GREEN_DARK,
        ).pack(
            side="left",
            padx=8,
        )

        self.make_button(
            audio_controls,
            text="■ Dừng Audio",
            command=self.stop_audio,
            bg=self.RED,
            hover=self.RED_DARK,
        ).pack(
            side="left",
            padx=8,
        )

        self.make_button(
            audio_controls,
            text="Lưu Audio sau Jitter",
            command=self.save_jittered_audio,
            bg="#58667A",
            hover="#465363",
        ).pack(
            side="right",
        )

        # Plots
        ideal_display = audio_for_display(
            data["ideal"]
        )

        jittered_display = audio_for_display(
            data["jittered"]
        )

        display_samples = min(
            len(ideal_display),
            int(data["fs"] * 0.05),
        )

        time_axis = (
            np.arange(display_samples)
            / data["fs"]
        )

        self.add_result_plot(
            body,
            title="1. Tín hiệu Audio đầu vào",
            description=(
                "Hiển thị 50 ms đầu của tín hiệu WAV gốc để quan sát waveform."
            ),
            plotter=lambda ax: self.plot_audio_input(
                ax,
                time_axis,
                ideal_display[:display_samples],
            ),
        )

        self.add_result_plot(
            body,
            title="2. Tín hiệu Audio sau Sampling Jitter",
            description=(
                "Hiển thị 50 ms đầu của tín hiệu sau khi mô phỏng timing jitter."
            ),
            plotter=lambda ax: self.plot_audio_output(
                ax,
                time_axis,
                jittered_display[:display_samples],
            ),
        )

        self.add_result_plot(
            body,
            title="3. Đồ thị suy giảm SNR theo Sampling Jitter",
            description=(
                "SNR của audio được tính cho nhiều mức sigma_t để "
                "quan sát xu hướng suy giảm chất lượng."
            ),
            plotter=lambda ax: self.plot_audio_snr(
                ax,
                data["sweep"],
                data["sigma_ns"],
                data["snr_db"],
            ),
        )

        bottom = tk.Frame(
            body,
            bg=self.BG,
            height=25,
        )
        bottom.pack(fill="x")

    def plot_audio_input(self, ax, time_axis, signal):
        ax.plot(
            time_axis,
            signal,
            linewidth=1.4,
            label="Original",
        )
        ax.set_title("Original Audio Input")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    def plot_audio_output(self, ax, time_axis, signal):
        ax.plot(
            time_axis,
            signal,
            linewidth=1.4,
            label="Jittered",
        )
        ax.set_title("Audio Output after Sampling Jitter")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right")

    def plot_audio_snr(self, ax, sweep, current_sigma_ns, current_snr):
        sigma_ns_values = sweep["sigma_values"] * 1e9

        ax.semilogx(
            sigma_ns_values,
            sweep["snr_values"],
            marker="o",
            linewidth=2,
            label="Audio SNR",
        )

        if current_sigma_ns > 0:
            ax.axvline(
                current_sigma_ns,
                linestyle=":",
                alpha=0.7,
                label="Current sigma_t",
            )

            if not np.isinf(current_snr):
                ax.scatter(
                    [current_sigma_ns],
                    [current_snr],
                    s=55,
                    zorder=5,
                )

        ax.set_title("SNR Degradation vs Sampling Jitter")
        ax.set_xlabel("sigma_t (ns)")
        ax.set_ylabel("SNR (dB)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend()

    # ========================================================
    # RESULT HELPERS
    # ========================================================

    def create_metric_card(
        self,
        parent,
        column,
        title,
        value,
    ):
        card = tk.Frame(
            parent,
            bg=self.BLUE_LIGHT,
            padx=18,
            pady=12,
        )

        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=7,
        )

        tk.Label(
            card,
            text=title,
            bg=self.BLUE_LIGHT,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        tk.Label(
            card,
            text=value,
            bg=self.BLUE_LIGHT,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 16, "bold"),
        ).pack(
            anchor="w",
            pady=(4, 0),
        )

    def add_result_plot(
        self,
        parent,
        title,
        description,
        plotter,
    ):
        card = self.create_card(parent)
        card.pack(
            fill="x",
            padx=30,
            pady=10,
        )

        tk.Label(
            card,
            text=title,
            bg=self.WHITE,
            fg=self.BLUE_DARK,
            font=("Segoe UI", 15, "bold"),
        ).pack(
            anchor="w",
            padx=24,
            pady=(20, 4),
        )

        tk.Label(
            card,
            text=description,
            bg=self.WHITE,
            fg=self.TEXT_LIGHT,
            font=("Segoe UI", 9),
        ).pack(
            anchor="w",
            padx=24,
            pady=(0, 10),
        )

        figure = Figure(
            figsize=(12, 4.4),
            dpi=100,
        )

        figure.patch.set_facecolor(
            self.WHITE
        )

        ax = figure.add_subplot(111)
        ax.set_facecolor(self.WHITE)

        plotter(ax)

        figure.tight_layout(
            pad=2.5
        )

        canvas = FigureCanvasTkAgg(
            figure,
            master=card,
        )

        widget = canvas.get_tk_widget()
        widget.configure(
            height=420
        )

        widget.pack(
            fill="x",
            expand=False,
            padx=15,
            pady=(0, 18),
        )

        canvas.draw()

    # ========================================================
    # AUDIO PLAYBACK
    # ========================================================

    def play_audio_file(self, file_path):
        self.stop_audio()

        file_path = str(file_path)

        try:
            if sys.platform.startswith("win"):
                import winsound

                winsound.PlaySound(
                    file_path,
                    winsound.SND_FILENAME
                    | winsound.SND_ASYNC,
                )

            elif sys.platform == "darwin":
                self.audio_process = subprocess.Popen(
                    [
                        "afplay",
                        file_path,
                    ]
                )

            else:
                self.audio_process = subprocess.Popen(
                    [
                        "aplay",
                        file_path,
                    ]
                )

        except Exception as error:
            messagebox.showerror(
                "Audio Playback Error",
                str(error),
            )

    def stop_audio(self):
        try:
            if sys.platform.startswith("win"):
                import winsound

                try:
                    winsound.PlaySound(
                        None,
                        winsound.SND_PURGE,
                    )

                except Exception:
                    winsound.PlaySound(
                        None,
                        0,
                    )

            else:
                if self.audio_process is not None:
                    if self.audio_process.poll() is None:
                        self.audio_process.terminate()

                    self.audio_process = None

        except Exception:
            pass

    def play_original_audio(self):
        if self.audio_path is None:
            messagebox.showwarning(
                "Audio",
                "Chưa chọn file WAV.",
            )
            return

        self.play_audio_file(
            self.audio_path
        )

    def play_jittered_audio(self):
        if not self.jittered_output_path.exists():
            messagebox.showwarning(
                "Audio",
                "Hãy chạy mô phỏng trước.",
            )
            return

        self.play_audio_file(
            self.jittered_output_path
        )

    def save_jittered_audio(self):
        if self.audio_jittered is None:
            messagebox.showwarning(
                "Audio",
                "Hãy chạy mô phỏng trước.",
            )
            return

        output_path = filedialog.asksaveasfilename(
            title="Lưu Audio sau Jitter",
            defaultextension=".wav",
            filetypes=[
                ("WAV Audio", "*.wav"),
            ],
            initialfile="jittered_audio.wav",
        )

        if not output_path:
            return

        try:
            save_audio(
                output_path,
                self.audio_jittered,
                self.audio_fs,
            )

            messagebox.showinfo(
                "Hoàn thành",
                "Đã lưu file Audio thành công.",
            )

        except Exception as error:
            messagebox.showerror(
                "Save Error",
                str(error),
            )

    # ========================================================
    # CLOSE
    # ========================================================

    def on_close(self):
        self.stop_audio()
        self.destroy()


if __name__ == "__main__":
    app = SamplingJitterApp()
    app.mainloop()
