import os
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageEnhance
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.video.io.VideoFileClip import VideoFileClip
from proglog import ProgressBarLogger

BG_COLOR = "#0F0F11"       
TEXT_COLOR = "#FFFFFF"     
MUTED_TEXT = "#A0A0A5"     
BUTTON_COLOR = "#202024"   
BORDER_COLOR = "#2A2A30"   

ctk.set_appearance_mode("Dark")

class CustomAppLogger(ProgressBarLogger):
    def __init__(self, app):
        super().__init__()
        self.app = app

    def callback(self, **changes):
        if 'index' in changes or 'bars' in changes:
            for bar_name, bar_data in self.bars.items():
                if bar_data['total'] > 0:
                    percentage = bar_data['index'] / bar_data['total']
                    self.app.target_file_val = percentage

class MediaConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("MicoConvert")
        self.geometry("560x470") 
        self.resizable(True, True)
        self.minsize(500, 470)
        self.configure(fg_color=BG_COLOR)

        self.file_queue = []
        self.is_converting = False
        self.output_directory = "" 

        self.current_file_val = 0.0
        self.target_file_val = 0.0
        self.current_total_val = 0.0
        self.target_total_val = 0.0
        self.animation_running = False
        self.target_animated_height = 470

        # Splash Screen Overlay Configuration
        self.splash_frame = ctk.CTkFrame(self, fg_color=BG_COLOR)
        self.splash_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        # Load logo asset for splash screen animation
        self.logo_path = "logo.png"
        self.original_logo = None
        self.logo_label = None
        
        if os.path.exists(self.logo_path):
            img = Image.open(self.logo_path).convert("RGBA")
            img = img.resize((120, 120), Image.Resampling.LANCZOS)
            self.original_logo = img
            
            blank_img = Image.new("RGBA", (120, 120), (15, 15, 17, 0))
            self.logo_tk = ImageTk.PhotoImage(blank_img)
            self.logo_label = ctk.CTkLabel(self.splash_frame, image=self.logo_tk, text="")
            self.logo_label.place(relx=0.5, rely=0.28, anchor="center")

        self.splash_title = ctk.CTkLabel(self.splash_frame, text="MicoConvert", font=ctk.CTkFont(size=36, weight="bold"), text_color=BG_COLOR)
        self.splash_title.place(relx=0.5, rely=0.48, anchor="center")

        self.splash_sub = ctk.CTkLabel(self.splash_frame, text="by itsmicooo098", font=ctk.CTkFont(size=16), text_color=BG_COLOR)
        self.splash_sub.place(relx=0.5, rely=0.58, anchor="center")

        if self.original_logo:
            self.after(200, lambda: self.fade_in_logo(0))
        else:
            self.after(200, lambda: self.fade_in_widget(self.splash_title, 0, self.on_title_faded))

    def interpolate_color(self, step, max_steps, target_hex):
        r_start, g_start, b_start = 15, 15, 17
        r_end = int(target_hex[1:3], 16)
        g_end = int(target_hex[3:5], 16)
        b_end = int(target_hex[5:7], 16)
        
        r = int(r_start + (r_end - r_start) * (step / max_steps))
        g = int(g_start + (g_end - g_start) * (step / max_steps))
        b = int(b_start + (b_end - b_start) * (step / max_steps))
        return f"#{r:02x}{g:02x}{b:02x}"

    def fade_in_logo(self, step):
        if step <= 20:
            alpha = step / 20.0
            enhancer = ImageEnhance.Brightness(self.original_logo)
            mod_img = enhancer.enhance(alpha)
            
            data = mod_img.getdata()
            new_data = []
            for item in data:
                if item[3] > 0:
                    new_data.append((item[0], item[1], item[2], int(item[3] * alpha)))
                else:
                    new_data.append(item)
            mod_img.putdata(new_data)

            self.logo_tk = ImageTk.PhotoImage(mod_img)
            self.logo_label.configure(image=self.logo_tk)
            self.after(20, lambda: self.fade_in_logo(step + 1))
        else:
            self.fade_in_widget(self.splash_title, 0, self.on_title_faded)

    def fade_in_widget(self, widget, step, callback):
        if step <= 20:
            color = self.interpolate_color(step, 20, TEXT_COLOR if widget == self.splash_title else MUTED_TEXT)
            widget.configure(text_color=color)
            self.after(20, lambda: self.fade_in_widget(widget, step + 1, callback))
        else:
            callback()

    def fade_out_splash(self, step):
        if step <= 20:
            alpha_inv = 1.0 - (step / 20.0)
            r_title, g_title, b_title = 255, 255, 255
            r_sub, g_sub, b_sub = 160, 160, 165
            r_bg, g_bg, b_bg = 15, 15, 17

            r_t = int(r_title - (r_title - r_bg) * (step / 20))
            g_t = int(g_title - (g_title - g_bg) * (step / 20))
            b_t = int(b_title - (b_title - b_bg) * (step / 20))

            r_s = int(r_sub - (r_sub - r_bg) * (step / 20))
            g_s = int(g_sub - (g_sub - g_bg) * (step / 20))
            b_s = int(b_sub - (b_sub - b_bg) * (step / 20))

            self.splash_title.configure(text_color=f"#{r_t:02x}{g_t:02x}{b_t:02x}")
            self.splash_sub.configure(text_color=f"#{r_s:02x}{g_s:02x}{b_s:02x}")
            
            if self.original_logo:
                enhancer = ImageEnhance.Brightness(self.original_logo)
                mod_img = enhancer.enhance(alpha_inv)
                self.logo_tk = ImageTk.PhotoImage(mod_img)
                self.logo_label.configure(image=self.logo_tk)

            self.after(20, lambda: self.fade_out_splash(step + 1))
        else:
            self.splash_frame.destroy()
            self.show_main_interface()

    def on_title_faded(self):
        self.after(150, lambda: self.fade_in_widget(self.splash_sub, 0, self.on_sub_faded))

    def on_sub_faded(self):
        self.after(1200, lambda: self.fade_out_splash(0))

    def show_main_interface(self):
        self.title_label = ctk.CTkLabel(self, text="MicoConvert", font=ctk.CTkFont(size=24, weight="bold"), text_color=BG_COLOR)
        self.title_label.pack(padx=30, pady=(25, 20), anchor="w")

        self.queue_textbox = ctk.CTkTextbox(self, height=140, fg_color="#16161A", text_color=TEXT_COLOR, border_color=BORDER_COLOR, border_width=1, activate_scrollbars=True)
        self.queue_textbox.pack(padx=30, pady=5, fill="x")
        self.queue_textbox.insert("0.0", "Your queue is empty. Add files to get started.\n")
        self.queue_textbox.configure(state="disabled", font=ctk.CTkFont(size=13))

        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(padx=30, pady=10, fill="x")

        self.select_btn = ctk.CTkButton(self.btn_frame, text="Add Files", command=self.browse_files, fg_color=BUTTON_COLOR, text_color=TEXT_COLOR, hover_color="#2D2D34", border_color=BORDER_COLOR, border_width=1, width=120)
        self.select_btn.pack(side="left")

        self.clear_btn = ctk.CTkButton(self.btn_frame, text="Clear Queue", command=self.clear_queue, fg_color="transparent", text_color="#FF5555", hover_color="#221111", width=120)
        self.clear_btn.pack(side="right")

        self.settings_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.settings_frame.pack(padx=30, pady=10, fill="x")

        self.dest_btn = ctk.CTkButton(self.settings_frame, text="Save Folder", command=self.browse_destination, fg_color=BUTTON_COLOR, text_color=TEXT_COLOR, hover_color="#2D2D34", border_color=BORDER_COLOR, border_width=1, width=120)
        self.dest_btn.grid(row=0, column=0, pady=5, sticky="w")
        
        self.dest_label = ctk.CTkLabel(self.settings_frame, text="Same folder as original files", text_color=MUTED_TEXT, font=ctk.CTkFont(size=13))
        self.dest_label.grid(row=0, column=1, padx=15, pady=5, sticky="w")

        self.format_label = ctk.CTkLabel(self.settings_frame, text="Convert to:", text_color=TEXT_COLOR, font=ctk.CTkFont(size=13))
        self.format_label.grid(row=1, column=0, pady=5, sticky="w")
        
        self.format_dropdown = ctk.CTkOptionMenu(
            self.settings_frame, 
            values=["mp3", "wav", "flac", "ogg", "mp4", "webm", "mkv", "gif"], 
            fg_color=BUTTON_COLOR, 
            button_color=BUTTON_COLOR, 
            button_hover_color="#2D2D34", 
            dropdown_fg_color="#16161A", 
            dropdown_text_color=TEXT_COLOR, 
            text_color=TEXT_COLOR, 
            width=120
        )
        self.format_dropdown.grid(row=1, column=1, padx=15, pady=5, sticky="w")

        self.progress_container = ctk.CTkFrame(self, fg_color="transparent")

        self.file_progress_label = ctk.CTkLabel(self.progress_container, text="File Progress: 0%", font=ctk.CTkFont(size=13), text_color=MUTED_TEXT)
        self.file_progress_label.pack(padx=30, pady=(10, 2), anchor="w")
        self.file_progress_bar = ctk.CTkProgressBar(self.progress_container, fg_color="#16161A", progress_color="#FFFFFF")
        self.file_progress_bar.pack(padx=30, pady=2, fill="x")
        self.file_progress_bar.set(0)

        self.total_progress_label = ctk.CTkLabel(self.progress_container, text="Overall Progress: 0/0 (0%)", font=ctk.CTkFont(size=13), text_color=MUTED_TEXT)
        self.total_progress_label.pack(padx=30, pady=(10, 2), anchor="w")
        self.total_progress_bar = ctk.CTkProgressBar(self.progress_container, fg_color="#16161A", progress_color="#555555")
        self.total_progress_bar.pack(padx=30, pady=2, fill="x")
        self.total_progress_bar.set(0)

        self.convert_btn = ctk.CTkButton(self, text="Start Conversion", command=self.start_conversion_thread, fg_color="#FFFFFF", text_color="#000000", hover_color="#E0E0E5", height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.convert_btn.pack(padx=30, pady=(20, 5), fill="x")

        self.status_label = ctk.CTkLabel(self, text="Status: Idle", text_color=MUTED_TEXT, font=ctk.CTkFont(size=12))
        self.status_label.pack(padx=30, pady=5)
        
        self.fade_in_main_header(0)

    def fade_in_main_header(self, step):
        if step <= 15:
            color = self.interpolate_color(step, 15, TEXT_COLOR)
            self.title_label.configure(text_color=color)
            self.after(20, lambda: self.fade_in_main_header(step + 1))

    def animate_progress(self):
        if not self.animation_running:
            return

        diff_file = self.target_file_val - self.current_file_val
        if abs(diff_file) > 0.002:
            self.current_file_val += diff_file * 0.15 
        else:
            self.current_file_val = self.target_file_val
        
        self.file_progress_bar.set(self.current_file_val)
        self.file_progress_label.configure(text=f"File Progress: {int(self.current_file_val * 100)}%")

        diff_total = self.target_total_val - self.current_total_val
        if abs(diff_total) > 0.002:
            self.current_total_val += diff_total * 0.15
        else:
            self.current_total_val = self.target_total_val
        
        self.total_progress_bar.set(self.current_total_val)
        
        self.after(16, self.animate_progress)

    def animate_window_expand(self, target_h):
        self.target_animated_height = target_h
        curr_h = self.winfo_height()
        curr_w = self.winfo_width()
        
        if curr_h < target_h:
            new_h = min(curr_h + 12, target_h)
            self.geometry(f"{curr_w}x{new_h}")
            self.after(10, lambda: self.animate_window_expand(target_h))
        elif curr_h > target_h:
            new_h = max(curr_h - 12, target_h)
            self.geometry(f"{curr_w}x{new_h}")
            self.after(10, lambda: self.animate_window_expand(target_h))

    def browse_files(self):
        file_paths = filedialog.askopenfilenames(
            title="Select Any Media Files",
            filetypes=[("All Files", "*.*")]
        )
        if file_paths:
            self.file_queue.extend(file_paths)
            self.update_queue_display()

    def browse_destination(self):
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.output_directory = folder
            display_path = os.path.basename(folder) if len(folder) < 35 else f"...{folder[-30:]}"
            self.dest_label.configure(text=display_path, text_color=TEXT_COLOR)

    def update_queue_display(self):
        self.queue_textbox.configure(state="normal")
        self.queue_textbox.delete("1.0", "end")
        if not self.file_queue:
            self.queue_textbox.insert("0.0", "Your queue is empty. Add files to get started.\n")
        else:
            for index, path in enumerate(self.file_queue, start=1):
                self.queue_textbox.insert("end", f" {index}. {os.path.basename(path)}\n")
        self.queue_textbox.configure(state="disabled")

    def clear_queue(self):
        if self.is_converting:
            return
        self.file_queue = []
        self.update_queue_display()
        
        self.animation_running = False
        self.current_file_val = 0.0
        self.target_file_val = 0.0
        self.current_total_val = 0.0
        self.target_total_val = 0.0
        self.file_progress_bar.set(0)
        self.total_progress_bar.set(0)
        
        self.progress_container.pack_forget()
        self.animate_window_expand(470)
        
        self.total_progress_label.configure(text="Overall Progress: 0/0 (0%)")
        self.file_progress_label.configure(text="File Progress: 0%")
        self.status_label.configure(text="Status: Idle", text_color=MUTED_TEXT)

    def start_conversion_thread(self):
        if not self.file_queue:
            messagebox.showerror("Error", "Please add files to the queue first.")
            return
        
        target_ext = self.format_dropdown.get()

        if self.is_converting: return

        self.is_converting = True
        self.convert_btn.configure(state="disabled", fg_color=BUTTON_COLOR, text_color=MUTED_TEXT)
        self.select_btn.configure(state="disabled")
        self.clear_btn.configure(state="disabled")
        self.dest_btn.configure(state="disabled")
        self.format_dropdown.configure(state="disabled")

        self.animate_window_expand(620)
        self.progress_container.pack(before=self.convert_btn, fill="x", pady=5)
        
        self.animation_running = True
        self.animate_progress()

        threading.Thread(target=self.process_queue, args=(target_ext,), daemon=True).start()

    def process_queue(self, target_ext):
        total_files = len(self.file_queue)
        success_count = 0
        failed_files = [] 
        custom_logger = CustomAppLogger(self)

        video_extensions = ['.mp4', '.webm', '.mkv', '.avi', '.mov', '.flv', '.wmv', '.m4v']
        audio_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac', '.wma']

        while self.file_queue:
            current_file = self.file_queue[0]
            file_name = os.path.basename(current_file)
            _, input_ext = os.path.splitext(file_name.lower())
            
            self.target_total_val = (success_count / total_files)
            self.total_progress_label.configure(text=f"Overall Progress: {success_count}/{total_files} ({int(self.current_total_val * 100)}%)")
            
            self.status_label.configure(text=f"Converting: {file_name}", text_color=TEXT_COLOR)
            self.target_file_val = 0.0

            try:
                base_name, _ = os.path.splitext(file_name)
                if self.output_directory:
                    output_file_path = os.path.join(self.output_directory, f"{base_name}.{target_ext}")
                else:
                    orig_dir = os.path.dirname(current_file)
                    output_file_path = os.path.join(orig_dir, f"{base_name}.{target_ext}")

                if input_ext in video_extensions:
                    if target_ext in ['mp3', 'wav', 'flac', 'ogg', 'aac', 'wma']:
                        clip = AudioFileClip(current_file)
                        clip.write_audiofile(output_file_path, bitrate="192k", logger=custom_logger)
                        clip.close()
                    else:
                        clip = VideoFileClip(current_file)
                        if target_ext == 'gif':
                            clip.write_gif(output_file_path, logger=custom_logger)
                        else:
                            codec = "libx264" if target_ext in ['mp4', 'mkv', 'mov'] else None
                            clip.write_videofile(output_file_path, codec=codec, logger=custom_logger)
                        clip.close()

                elif input_ext in audio_extensions:
                    if target_ext in ['mp3', 'wav', 'flac', 'ogg', 'aac', 'wma']:
                        clip = AudioFileClip(current_file)
                        clip.write_audiofile(output_file_path, bitrate="192k", logger=custom_logger)
                        clip.close()
                    else:
                        raise ValueError(f"Cannot map track formats.")
                else:
                    try:
                        clip = VideoFileClip(current_file)
                        clip.write_videofile(output_file_path, logger=custom_logger)
                        clip.close()
                    except:
                        clip = AudioFileClip(current_file)
                        clip.write_audiofile(output_file_path, bitrate="192k", logger=custom_logger)
                        clip.close()
                
                success_count += 1
            except Exception as e:
                print(f"Error handling file {file_name}: {e}")
                failed_files.append((file_name, str(e)))
            
            self.file_queue.pop(0)
            self.update_queue_display()

        self.target_total_val = 1.0
        self.target_file_val = 1.0
        self.total_progress_label.configure(text=f"Overall Progress: {success_count}/{total_files} (100%)")
        
        self.animation_running = False
        self.is_converting = False
        
        self.convert_btn.configure(state="normal", fg_color="#FFFFFF", text_color="#000000")
        self.select_btn.configure(state="normal")
        self.clear_btn.configure(state="normal")
        self.dest_btn.configure(state="normal")
        self.format_dropdown.configure(state="normal")

        if failed_files:
            error_message = f"Batch finished processing with errors.\n\nSuccessfully converted: {success_count} files.\nFailed: {len(failed_files)} files.\n\n--- ERROR SUMMARY ---\n"
            for name, reason in failed_files:
                error_message += f"\n• File: {name}\n  Reason: {reason}\n"
            
            self.status_label.configure(text="Finished with errors", text_color="#FF5555")
            messagebox.showwarning("Conversion Report - Issues Encountered", error_message)
        else:
            self.status_label.configure(text="Finished!", text_color="green")
            messagebox.showinfo("Done", f"All {success_count} files have been successfully processed!")

if __name__ == "__main__":
    app = MediaConverterApp()
    app.mainloop()
