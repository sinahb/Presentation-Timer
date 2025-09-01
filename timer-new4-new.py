import sys
import os
from tkinter import *
from tkinter import simpledialog, messagebox
import time
import threading
from PIL import Image, ImageTk

def resource_path(relative_path):
    """ 
    دریافت مسیر درست فایل در حالت exe یا حالت عادی 
    """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class CountdownTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("Presentation Timer")

        # --- خواندن زمان‌ها از فایل ---
        self.time_list = []
        self.current_time_index = -1
        self.load_times()

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        self.window_height = 90
        button_frame_width = 120
        self.canvas_width = screen_width - button_frame_width
        total_window_width = screen_width

        initial_x = 0
        initial_y = 0

        self.root.geometry(f"{total_window_width}x{self.window_height}+{initial_x}+{initial_y}")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        self.offset_x = 0
        self.offset_y = 0
        self.running = False
        self.flashing = False
        self.paused = False

        self.main_frame = Frame(root, bg="black")
        self.main_frame.pack(fill=BOTH, expand=True)

        self.button_frame = Frame(self.main_frame, bg="black", width=button_frame_width)
        self.button_frame.pack(side=RIGHT, fill=Y, padx=10)
        self.button_frame.pack_propagate(False)

        # دکمه اصلی برنامه که عملکردش تغییر می‌کند
        self.action_button = Button(self.button_frame, text="Start", command=self.handle_action_button,
                                      font=("Helvetica", 12), bg="#2ecc71", fg="white",
                                      relief="raised", bd=3, padx=10)
        self.action_button.pack(expand=True, fill=BOTH, pady=(10, 5))

        self.stop_button = Button(self.button_frame, text="Stop / Close", command=self.stop_timer,
                                    font=("Helvetica", 12), bg="#e74c3c", fg="white",
                                    relief="raised", bd=3, padx=10)
        self.stop_button.pack(expand=True, fill=BOTH, pady=(5, 10))

        self.canvas = Canvas(self.main_frame, width=self.canvas_width, height=self.window_height, highlightthickness=0, bg="black")
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.start_move)
        self.canvas.bind("<B1-Motion>", self.do_move)
        self.canvas.bind("<ButtonRelease-1>", self.snap_position)
        
        # آماده‌سازی اولیه تایمر بدون شروع آن
        self.total_seconds = (self.time_list[0] * 60) if self.time_list else 0
        self.remaining_seconds = self.total_seconds

        font_size = int(self.window_height * 0.4)
        self.progress_bar = self.canvas.create_rectangle(0, 0, 0, self.window_height, fill="green", width=0)
        self.timer_text = self.canvas.create_text(self.canvas_width / 2, self.window_height / 2, text="", font=("Helvetica", font_size, "bold"), fill="white")
        
        # متن پیام اتمام زمان
        msg_font_size = int(self.window_height * 0.5)
        self.end_message = self.canvas.create_text(self.canvas_width / 2, self.window_height / 2, text="Time's Up!", font=("Helvetica", msg_font_size, "bold"), fill="red", state='hidden')
        
        try:
            logo_path = resource_path("logo_left.png")
            original_img = Image.open(logo_path)
            logo_height = int(self.window_height * 0.8)
            aspect_ratio = original_img.width / original_img.height
            logo_width = int(logo_height * aspect_ratio)
            resized_img = original_img.resize((logo_width, logo_height), Image.Resampling.LANCZOS)
            self.logo_img = ImageTk.PhotoImage(resized_img)
            logo_x_position = self.canvas_width * 0.10
            self.logo_id = self.canvas.create_image(logo_x_position, self.window_height / 2, image=self.logo_img, anchor=CENTER)
            self.canvas.tag_lower(self.logo_id, self.timer_text)
        except Exception as e:
            print(f"Could not load logo: {e}")

        self.update_timer()
        self.keep_on_top() # فراخوانی تابع برای نگه داشتن پنجره در بالاترین سطح

    def load_times(self):
        """
        زمان‌ها را از فایل times.txt می‌خواند. اگر فایل نباشد، آن را ایجاد می‌کند.
        """
        try:
            with open("times.txt", "r") as f:
                for line in f:
                    try:
                        self.time_list.append(int(line.strip()))
                    except ValueError:
                        pass # از خطوط غیر عددی صرف‌نظر می‌شود
            if not self.time_list:
                raise FileNotFoundError # اگر فایل خالی باشد، مقادیر پیش‌فرض را ایجاد کن
        except FileNotFoundError:
            self.time_list = [5, 10, 3]
            with open("times.txt", "w") as f:
                f.write("5\n10\n3\n")

    def handle_action_button(self):
        """
        عملکرد دکمه اصلی را بر اساس وضعیت فعلی برنامه مدیریت می‌کند.
        """
        if self.flashing: # اگر در حالت چشمک‌زن (پایان تایمر) باشد
            self.start_next_timer()
        elif not self.running and not self.paused: # اگر در حالت اولیه باشد
             self.start_next_timer()
        else: # اگر در حال اجرا باشد، توقف/ادامه می‌دهد
            self.toggle_pause()

    def start_next_timer(self):
        self.current_time_index += 1
        if self.current_time_index >= len(self.time_list):
            self.action_button.config(text="Finish", bg="#34495e", state="disabled")
            self.canvas.itemconfig(self.timer_text, text="Done!")
            self.canvas.itemconfig(self.end_message, state='hidden')
            return

        # ریست کردن وضعیت‌ها برای تایمر جدید
        self.canvas.itemconfig(self.end_message, state='hidden')
        self.canvas.config(bg="black")
        self.flashing = False
        self.paused = False
        self.running = True
        
        self.total_seconds = self.time_list[self.current_time_index] * 60
        self.remaining_seconds = self.total_seconds
        
        self.action_button.config(text="Pause", bg="#f39c12")
        self.update_timer()
        
        # شروع شمارش معکوس در یک نخ جدید
        threading.Thread(target=self.countdown, daemon=True).start()

    def toggle_pause(self):
        if not self.running: return
        self.paused = not self.paused
        if self.paused:
            self.action_button.config(text="Resume", bg="#2980b9")
        else:
            self.action_button.config(text="Pause", bg="#f39c12")

    def countdown(self):
        while self.running and self.remaining_seconds >= 0:
            while self.paused:
                if not self.running: return
                time.sleep(0.1)
            
            self.root.after(0, self.update_timer)
            time.sleep(1)
            self.remaining_seconds -= 1

        if self.running:
            self.remaining_seconds = 0
            self.root.after(0, self.update_timer)
            self.running = False
            self.flashing = True
            self.root.after(0, self.flash_effect)

    def flash_effect(self):
        if not self.flashing:
            self.canvas.config(bg="black")
            return
            
        self.canvas.itemconfig(self.timer_text, state='hidden')
        self.canvas.itemconfig(self.logo_id, state='hidden')
        self.canvas.itemconfig(self.end_message, state='normal')
        
        next_button_text = "Start Next" if self.current_time_index < len(self.time_list) - 1 else "Finish"
        self.action_button.config(text=next_button_text, bg="#2ecc71")
        
        current_bg = self.canvas.cget("bg")
        new_fill = "white" if current_bg == "red" else "red"
        self.canvas.config(bg=new_fill)
        self.root.after(500, self.flash_effect)

    def update_timer(self):
        if self.flashing: return

        self.canvas.itemconfig(self.timer_text, state='normal')
        self.canvas.itemconfig(self.logo_id, state='normal')
        
        percent_elapsed = 1 - (self.remaining_seconds / self.total_seconds) if self.total_seconds > 0 else 1
        current_canvas_width = self.canvas.winfo_width()
        bar_width = current_canvas_width * percent_elapsed

        if percent_elapsed < 0.7: color, text_color = "green", "white"
        elif percent_elapsed < 0.9: color, text_color = "yellow", "black"
        else: color, text_color = "red", "white"

        self.canvas.itemconfig(self.progress_bar, fill=color)
        self.canvas.coords(self.progress_bar, 0, 0, bar_width, self.window_height)

        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.canvas.itemconfig(self.timer_text, text=f"{minutes:02d}:{seconds:02d}", fill=text_color)
        self.canvas.coords(self.timer_text, current_canvas_width / 2, self.window_height / 2)

    def start_move(self, event):
        self.offset_x = event.x
        self.offset_y = event.y

    def do_move(self, event):
        x = self.root.winfo_pointerx() - self.offset_x
        y = self.root.winfo_pointery() - self.offset_y
        self.root.geometry(f"+{x}+{y}")

    def snap_position(self, event=None):
        screen_height = self.root.winfo_screenheight()
        new_x = 0
        current_y = self.root.winfo_y()
        mid_screen_y = screen_height // 2
        new_y = 0 if current_y + (self.window_height // 2) < mid_screen_y else screen_height - self.window_height
        self.root.geometry(f"+{new_x}+{new_y}")

    def keep_on_top(self):
        """
        این تابع به صورت دوره‌ای پنجره را به بالاترین سطح می‌آورد تا روی برنامه‌های تمام‌صفحه باقی بماند.
        """
        # self.root.lift() # این خط حذف شد تا از گرفتن فوکوس جلوگیری شود و پرزنتر به درستی کار کند
        self.root.attributes('-topmost', True)
        self.root.after(2000, self.keep_on_top) # هر ۲ ثانیه یکبار تکرار می‌شود

    def stop_timer(self):
        self.running = False
        self.flashing = False
        self.root.destroy()

if __name__ == "__main__":
    root = Tk()
    app = CountdownTimer(root)
    app.snap_position()
    root.mainloop()

