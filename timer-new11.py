import sys
import os
from tkinter import *
from tkinter import messagebox
import time
import threading

def resource_path(relative_path):
    """ 
    دریافت مسیر درست فایل در حالت exe یا حالت عادی 
    """
    # بررسی می‌کند که آیا برنامه به صورت فایل اجرایی (.exe) در حال اجرا است یا نه
    if getattr(sys, 'frozen', False):
        # اگر فایل اجرایی بود، مسیر دایرکتوری آن را به عنوان مسیر پایه در نظر بگیر
        base_path = os.path.dirname(sys.executable)
    else:
        # در غیر این صورت (یعنی اگر به صورت اسکریپت .py اجرا شده)، مسیر دایرکتوری خود اسکریپت را در نظر بگیر
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class CountdownTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("Circular Presentation Timer")

        self.time_list = []
        self.current_time_index = -1
        self.load_times()

        self.window_size = 160 # اندازه پنجره ۶۰ درصد کوچک‌تر شد
        self.button_height = 60
        total_height = self.window_size + self.button_height

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        initial_x = (screen_width // 2) - (self.window_size // 2)
        initial_y = (screen_height // 2) - (total_height // 2)

        self.root.geometry(f"{self.window_size}x{total_height}+{initial_x}+{initial_y}")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)
        # برای داشتن گوشه‌های گرد و ظاهر بهتر (ممکن است در همه سیستم‌ها کار نکند)
        self.root.config(bg="black")

        self.offset_x = 0
        self.offset_y = 0
        self.running = False
        self.flashing = False
        self.paused = False

        self.main_frame = Frame(root, bg="black")
        self.main_frame.pack(fill=BOTH, expand=True)

        self.canvas = Canvas(self.main_frame, width=self.window_size, height=self.window_size, bg="black", highlightthickness=0)
        self.canvas.pack()

        self.button_frame = Frame(self.main_frame, bg="black", height=self.button_height)
        self.button_frame.pack(fill=X, expand=True)

        self.action_button = Button(self.button_frame, text="Start", command=self.handle_action_button, font=("Helvetica", 12), bg="#2ecc71", fg="white", relief="flat", bd=0)
        self.action_button.pack(side=LEFT, expand=True, fill=BOTH, padx=10, pady=10)

        self.stop_button = Button(self.button_frame, text="Stop / Close", command=self.stop_timer, font=("Helvetica", 12), bg="#e74c3c", fg="white", relief="flat", bd=0)
        self.stop_button.pack(side=RIGHT, expand=True, fill=BOTH, padx=10, pady=10)

        self.canvas.bind("<ButtonPress-1>", self.start_move)
        self.canvas.bind("<B1-Motion>", self.do_move)

        padding = 30
        arc_width = 15
        coords = (padding, padding, self.window_size - padding, self.window_size - padding)

        self.canvas.create_arc(coords, start=0, extent=360, outline="#333", style=ARC, width=arc_width)
        self.progress_arc = self.canvas.create_arc(coords, start=90, extent=0, outline="green", style=ARC, width=arc_width)
        
        self.total_seconds = (self.time_list[0] * 60) if self.time_list else 0
        self.remaining_seconds = self.total_seconds

        font_size = int(self.window_size * 0.2)
        self.timer_text = self.canvas.create_text(self.window_size/2, self.window_size/2, text="", font=("Helvetica", font_size, "bold"), fill="white")
        
        msg_font_size = int(self.window_size * 0.15)
        self.end_message = self.canvas.create_text(self.window_size/2, self.window_size/2, text="Time's Up!", font=("Helvetica", msg_font_size, "bold"), fill="red", state='hidden')

        self.update_timer()
        self.keep_on_top() # فراخوانی تابع برای نگه داشتن پنجره در بالاترین سطح

    def load_times(self):
        self.time_list = [] # پاک کردن لیست زمان‌های قبلی قبل از بارگذاری مجدد
        file_path = resource_path("times.txt")
        if os.path.exists(file_path):
            # اگر فایل وجود دارد، آن را بخوان
            try:
                with open(file_path, "r", encoding='utf-8') as f:
                    lines = f.readlines()
                for line in lines:
                    cleaned_line = line.strip()
                    if cleaned_line:
                        try:
                            time_val = int(cleaned_line)
                            if time_val > 0:
                                self.time_list.append(time_val)
                        except ValueError:
                            pass  # خطوطی که عدد نیستند نادیده گرفته می‌شوند
                
                if not self.time_list:
                    # فایل پیدا شد اما خالی است یا محتوای معتبری ندارد
                    messagebox.showwarning(
                        "File Empty",
                        f"فایل times.txt شما در مسیر زیر خالی است یا محتوای عددی معتبری ندارد:\n\n{file_path}\n\nبرنامه از زمان‌های پیش‌فرض استفاده می‌کند."
                    )
                    self.time_list = [5, 10, 3]

            except Exception as e:
                # خطای دیگری در خواندن فایل رخ داده است
                messagebox.showerror("Read Error", f"خطا در خواندن فایل times.txt: {e}")
                self.time_list = [5, 10, 3]
        else:
            # اگر فایل وجود ندارد، یک فایل نمونه ایجاد کن
            messagebox.showwarning(
                "File Not Found",
                f"فایل times.txt در مسیر زیر پیدا نشد:\n\n{file_path}\n\nبرنامه یک فایل نمونه با زمان‌های پیش‌فرض (۵، ۱۰ و ۳ دقیقه) ایجاد می‌کند."
            )
            self.time_list = [5, 10, 3]
            try:
                with open(file_path, "w", encoding='utf-8') as f:
                    f.write("5\n10\n3\n")
            except IOError as write_error:
                messagebox.showerror("Write Error", f"امکان ایجاد فایل نمونه وجود نداشت: {write_error}")

    def handle_action_button(self):
        button_text = self.action_button.cget("text")
        if button_text == "Restart":
            self.restart_sequence()
        elif self.flashing:
            self.start_next_timer()
        elif not self.running and not self.paused:
             self.start_next_timer()
        else:
            self.toggle_pause()

    def start_next_timer(self):
        self.current_time_index += 1
        if self.current_time_index >= len(self.time_list):
            self.action_button.config(text="Restart", bg="#95a5a6", state="normal")
            self.canvas.itemconfig(self.timer_text, text="Done!")
            self.canvas.itemconfig(self.end_message, state='hidden')
            self.running = False
            self.flashing = False
            return

        self.canvas.itemconfig(self.end_message, state='hidden')
        self.flashing = False
        self.paused = False
        self.running = True
        
        self.total_seconds = self.time_list[self.current_time_index] * 60
        self.remaining_seconds = self.total_seconds
        
        self.action_button.config(text="Pause", bg="#f39c12")
        self.update_timer()
        
        threading.Thread(target=self.countdown, daemon=True).start()

    def restart_sequence(self):
        """
        تایمر را ریست کرده و فایل times.txt را دوباره بارگذاری می‌کند.
        """
        self.running = False
        self.flashing = False
        self.paused = False
        
        self.current_time_index = -1
        self.load_times()
        
        self.total_seconds = (self.time_list[0] * 60) if self.time_list else 0
        self.remaining_seconds = self.total_seconds
        
        self.action_button.config(text="Start", bg="#2ecc71")
        self.update_timer()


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
            self.canvas.itemconfig(self.end_message, fill="red") # Reset color
            return
            
        self.canvas.itemconfig(self.timer_text, state='hidden')
        self.canvas.itemconfig(self.end_message, state='normal')
        
        next_button_text = "Start Next" if self.current_time_index < len(self.time_list) - 1 else "Finish"
        if next_button_text == "Finish":
             self.action_button.config(text="Restart", bg="#95a5a6", state="normal")
        else:
            self.action_button.config(text=next_button_text, bg="#2ecc71")

        
        current_fill = self.canvas.itemcget(self.end_message, "fill")
        new_fill = "white" if current_fill == "red" else "red"
        self.canvas.itemconfig(self.end_message, fill=new_fill)
        
        self.root.after(500, self.flash_effect)

    def update_timer(self):
        if self.flashing: return

        self.canvas.itemconfig(self.timer_text, state='normal')
        
        percent_elapsed = 1 - (self.remaining_seconds / self.total_seconds) if self.total_seconds > 0 else 1
        angle = percent_elapsed * 360

        if percent_elapsed < 0.7: 
            color, text_color = "green", "white"
        elif percent_elapsed < 0.9: 
            color, text_color = "yellow", "black"
        else: 
            color, text_color = "red", "white"

        self.canvas.itemconfig(self.progress_arc, outline=color, extent=-angle)

        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        self.canvas.itemconfig(self.timer_text, text=f"{minutes:02d}:{seconds:02d}", fill=text_color)

    def start_move(self, event):
        self.offset_x = event.x
        self.offset_y = event.y

    def do_move(self, event):
        x = self.root.winfo_pointerx() - self.offset_x
        y = self.root.winfo_pointery() - self.offset_y
        self.root.geometry(f"+{x}+{y}")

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
    root.mainloop()

