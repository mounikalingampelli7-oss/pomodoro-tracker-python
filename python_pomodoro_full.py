import tkinter as tk
from tkinter import messagebox
import time
import threading
import csv
import os
import winsound
from datetime import datetime

# ML imports
from sklearn.tree import DecisionTreeClassifier
import pickle
import numpy as np

# Activity tracking
from pynput import keyboard, mouse

# -----------------------------------------------------------
# GLOBAL ACTIVITY COUNTERS
# -----------------------------------------------------------
keystrokes = 0
mouse_moves = 0

def on_key_press(key):
    global keystrokes
    keystrokes += 1

def on_move(x, y):
    global mouse_moves
    mouse_moves += 1

keyboard_listener = keyboard.Listener(on_press=on_key_press)
mouse_listener = mouse.Listener(on_move=on_move)

keyboard_listener.start()
mouse_listener.start()


# -----------------------------------------------------------
# ML MODEL SETUP
# -----------------------------------------------------------
MODEL_FILE = "productivity_model.pkl"

def train_default_model():
    X = [
        [200, 300], [150, 250], [180, 220],   # productive
        [5, 10], [10, 15], [2, 3]              # not productive
    ]
    y = [1, 1, 1, 0, 0, 0]

    model = DecisionTreeClassifier()
    model.fit(X, y)

    with open(MODEL_FILE, "wb") as f:
        pickle.dump(model, f)

    return model

def load_or_train_model():
    if os.path.exists(MODEL_FILE):
        with open(MODEL_FILE, "rb") as f:
            return pickle.load(f)
    else:
        return train_default_model()

model = load_or_train_model()


# -----------------------------------------------------------
# SOUND ALERT (built-in – works on all Windows)
# -----------------------------------------------------------
def play_sound():
    winsound.Beep(1000, 500)  # frequency 1000 Hz, 500 ms


# -----------------------------------------------------------
# LOG SESSION TO CSV
# -----------------------------------------------------------
def save_session(duration, ks, mm, label):
    file_exists = os.path.isfile("sessions.csv")

    with open("sessions.csv", "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Timestamp", "Duration (min)", "Keystrokes", "Mouse Moves", "Label"])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            duration, ks, mm, label
        ])


# -----------------------------------------------------------
# MAIN POMODORO LOGIC
# -----------------------------------------------------------
running = False
remaining = 0

def start_pomodoro():
    global running, remaining, keystrokes, mouse_moves
    duration = int(duration_entry.get())

    keystrokes = 0
    mouse_moves = 0
    remaining = duration * 60
    running = True

    start_button.config(state="disabled")
    stop_button.config(state="normal")

    threading.Thread(target=run_timer).start()


def run_timer():
    global running, remaining, keystrokes, mouse_moves

    while running and remaining > 0:
        mins = remaining // 60
        secs = remaining % 60
        timer_label.config(text=f"{mins:02d}:{secs:02d}")
        time.sleep(1)
        remaining -= 1

    if running:
        finish_session()

def stop_pomodoro():
    global running
    running = False
    timer_label.config(text="Stopped")
    start_button.config(state="normal")
    stop_button.config(state="disabled")


def finish_session():
    global running
    running = False
    play_sound()

    ks = keystrokes
    mm = mouse_moves

    # ML Prediction
    prediction = model.predict([[ks, mm]])[0]
    label = "Productive" if prediction == 1 else "Not Productive"

    save_session(int(duration_entry.get()), ks, mm, label)

    messagebox.showinfo("Session Complete",
                        f"Keystrokes: {ks}\nMouse Moves: {mm}\n\nProductivity: {label}")

    start_button.config(state="normal")
    stop_button.config(state="disabled")


# -----------------------------------------------------------
# GUI (Tkinter)
# -----------------------------------------------------------
root = tk.Tk()
root.title("Pomodoro ML — AI Productivity Timer")
root.geometry("350x300")
root.resizable(False, False)

title_label = tk.Label(root, text="Pomodoro ML Timer", font=("Arial", 18, "bold"))
title_label.pack(pady=10)

duration_label = tk.Label(root, text="Enter Duration (minutes):", font=("Arial", 12))
duration_label.pack()

duration_entry = tk.Entry(root, font=("Arial", 12), width=10)
duration_entry.insert(0, "1")  # default = 1 minute
duration_entry.pack(pady=5)

timer_label = tk.Label(root, text="00:00", font=("Arial", 40))
timer_label.pack(pady=10)

start_button = tk.Button(root, text="Start", font=("Arial", 12), width=10, command=start_pomodoro)
start_button.pack(pady=5)

stop_button = tk.Button(root, text="Stop", font=("Arial", 12), width=10, state="disabled", command=stop_pomodoro)
stop_button.pack(pady=5)


root.mainloop()
try:
    root.mainloop()
except KeyboardInterrupt:
    pass

