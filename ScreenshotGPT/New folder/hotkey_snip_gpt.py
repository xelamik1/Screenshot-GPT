import io
import os
import pytesseract
import openai
from PIL import ImageGrab, Image
from pynput import keyboard
import tkinter as tk

# Set OpenAI key
openai.api_key = os.getenv("OPENAI_API_KEY")

def ocr_and_solve(image: Image.Image):
    """Extract text from image and send to GPT for solving."""
    text = pytesseract.image_to_string(image)
    prompt = f"Extract any problems from the text below and solve them:\n\n{text}"
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a problem-solving assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )
    answer = response.choices[0].message.content
    show_answer(answer)

def show_answer(answer):
    """Show GPT answer in a popup window."""
    win = tk.Tk()
    win.title("GPT Answer")
    txt = tk.Text(win, wrap="word", width=80, height=25)
    txt.insert("1.0", answer)
    txt.pack(expand=True, fill="both")
    win.mainloop()

def start_snip():
    """Show a fullscreen overlay to select region."""
    root = tk.Tk()
    root.attributes('-fullscreen', True)
    root.attributes('-alpha', 0.3)
    root.configure(bg='gray')
    root.lift()
    root.attributes('-topmost', True)

    start_x = start_y = end_x = end_y = 0
    canvas = tk.Canvas(root, cursor="cross", bg="gray")
    canvas.pack(fill=tk.BOTH, expand=True)

    def on_mouse_down(event):
        nonlocal start_x, start_y
        start_x, start_y = event.x, event.y

    def on_mouse_drag(event):
        nonlocal end_x, end_y
        end_x, end_y = event.x, event.y
        canvas.delete("rect")
        canvas.create_rectangle(start_x, start_y, end_x, end_y, outline="red", width=2, tags="rect")

    def on_mouse_up(event):
        nonlocal end_x, end_y
        end_x, end_y = event.x, event.y
        root.destroy()
        x1, y1 = min(start_x, end_x), min(start_y, end_y)
        x2, y2 = max(start_x, end_x), max(start_y, end_y)
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
        ocr_and_solve(img)

    canvas.bind("<ButtonPress-1>", on_mouse_down)
    canvas.bind("<B1-Motion>", on_mouse_drag)
    canvas.bind("<ButtonRelease-1>", on_mouse_up)
    root.mainloop()

def on_activate():
    print("Hotkey pressed → Starting snip tool")
    start_snip()

hotkey = {keyboard.Key.ctrl_l, keyboard.Key.alt_l, keyboard.KeyCode(char='g')}
current_keys = set()

def on_press(key):
    if key in hotkey:
        current_keys.add(key)
    if all(k in current_keys for k in hotkey):
        on_activate()

def on_release(key):
    if key in current_keys:
        current_keys.remove(key)

with keyboard.Listener(on_press=on_press, on_release=on_release) as l:
    l.join()
