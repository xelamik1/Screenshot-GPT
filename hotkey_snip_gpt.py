import os
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from PIL import ImageGrab, Image, ImageTk
import pytesseract
import openai
from datetime import datetime

# Replace with your actual OpenAI API key securely
openai.api_key = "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"

previous_chats = []

class ScreenshotGPTApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Screenshot GPT - Dark Mode")
        self.root.configure(bg='#1e1e1e')

        self.chat_history = []
        self.screenshot_img = None

        self.setup_ui()

        # Use Tkinter key binding for hotkey instead of pynput for better integration
        self.root.bind_all('<Control-F8>', lambda e: self.start_snip())
        self.root.bind_all('<Escape>', self.cancel_snip)

        self.overlay = None
        self.start_x = self.start_y = self.end_x = self.end_y = 0

    def setup_ui(self):
        self.left_frame = tk.Frame(self.root, bg='#2e2e2e', width=200)
        self.left_frame.pack(side=tk.LEFT, fill=tk.Y)

        self.history_label = tk.Label(self.left_frame, text="Previous Answers", bg='#2e2e2e', fg='white')
        self.history_label.pack(pady=10)

        self.chat_listbox = tk.Listbox(self.left_frame, bg='#2e2e2e', fg='white')
        self.chat_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.chat_listbox.bind('<<ListboxSelect>>', self.display_previous_chat)

        self.right_frame = tk.Frame(self.root, bg='#1e1e1e')
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.button_frame = tk.Frame(self.right_frame, bg='#1e1e1e')
        self.button_frame.pack(anchor='nw', padx=10, pady=10)

        self.snip_button = ttk.Button(self.button_frame, text="Take Screenshot", command=self.start_snip)
        self.snip_button.grid(row=0, column=0, padx=5)

        self.hotkey_label = tk.Label(
            self.button_frame,
            text="Hotkey: Ctrl + F8 | Cancel with ESC",
            fg="white", bg="#1e1e1e"
        )
        self.hotkey_label.grid(row=0, column=1, padx=10)

        self.answer_text = tk.Text(self.right_frame, bg='#1e1e1e', fg='white', wrap='word')
        self.answer_text.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)

        self.image_preview = tk.Label(self.right_frame, bg='#1e1e1e')
        self.image_preview.pack(pady=10)

    def start_snip(self):
        if self.overlay:
            # If already active, ignore
            return
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)
        self.overlay.configure(bg='gray')
        self.overlay.attributes('-topmost', True)

        self.canvas = tk.Canvas(self.overlay, cursor="cross", bg="gray")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.start_x = self.start_y = self.end_x = self.end_y = 0

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)

        # Focus so that ESC key is captured by the overlay
        self.overlay.focus_set()
        self.overlay.bind("<Escape>", lambda e: self.cancel_snip())

    def cancel_snip(self, event=None):
        if self.overlay:
            self.overlay.destroy()
            self.overlay = None

    def on_mouse_down(self, event):
        self.start_x, self.start_y = event.x_root, event.y_root

    def on_mouse_drag(self, event):
        self.end_x, self.end_y = event.x_root, event.y_root
        self.canvas.delete("rect")
        self.canvas.create_rectangle(self.start_x, self.start_y, self.end_x, self.end_y, outline="red", width=2, tags="rect")

    def on_mouse_up(self, event):
        self.end_x, self.end_y = event.x_root, event.y_root
        if self.overlay:
            self.overlay.destroy()
            self.overlay = None

        x1, y1 = min(self.start_x, self.end_x), min(self.start_y, self.end_y)
        x2, y2 = max(self.start_x, self.end_x), max(self.start_y, self.end_y)

        try:
            img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to grab screenshot: {e}")
            return

        self.process_image(img)

    def process_image(self, image):
        text = pytesseract.image_to_string(image).strip()
        prompt = f"""Extract any problems from the text below and solve them. If there is A,B,C,D answer letter choices also provide the answer via the letter choice. 

Here is the text extracted from the screenshot:

{text}
"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that solves problems from screenshots."},
                    {"role": "user", "content": prompt}
                ]
            )
            answer = response.choices[0].message.content.strip()
        except Exception as e:
            answer = f"Error: {e}"

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        previous_chats.append((timestamp, answer, image))
        self.chat_listbox.insert(tk.END, timestamp)
        self.answer_text.delete("1.0", tk.END)
        self.answer_text.insert(tk.END, answer)
        self.show_image(image)

    def display_previous_chat(self, event):
        if not self.chat_listbox.curselection():
            return
        idx = self.chat_listbox.curselection()[0]
        timestamp, answer, image = previous_chats[idx]
        self.answer_text.delete("1.0", tk.END)
        self.answer_text.insert(tk.END, answer)
        self.show_image(image)

    def show_image(self, image):
        image_copy = image.copy()
        image_copy.thumbnail((200, 200))
        tk_img = ImageTk.PhotoImage(image_copy)
        self.image_preview.configure(image=tk_img)
        self.image_preview.image = tk_img

if __name__ == '__main__':
    root = tk.Tk()
    app = ScreenshotGPTApp(root)
    root.mainloop()
