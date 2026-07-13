import datetime
import configparser
from pathlib import Path
from threading import Thread

import tkinter as tk
from tkinter import filedialog, ttk

from just_playback import Playback


# from string import Template
# from tkinter import Tk, Button, Label, Entry, Frame, filedialog, ttk
# import helper


CONFIG_FILE = "config.ini"
BASE_PATH = Path(__file__).parent


# Method to read config file settings
def read_config(config_file):
    config_obj = configparser.ConfigParser()
    config_obj.read(config_file)
    return config_obj


# def save_config(config_file, config_data):
#     """Save the configuration to the file."""
#     with open(config_file, "w") as file:
#         for key, value in config_data.items():
#             file.write(f'{key} = {value}')

def save_config(config_file, config_obj, section, field, value):
    config_obj[section][field] = value
    with open(config_file, "w") as file_obj:
        config_obj.write(file_obj)
    return

def strf_delta(time_delta):
    d = {
        "D": time_delta // 86400,
        "H": time_delta // 3600,
        "M": (time_delta // 60) % 60,
        "S": time_delta % 60
    }
    return f'{d["H"]:0>2d}:{d["M"]:0>2d}:{d["S"]:0>2d}'

class EventTimer(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)

        self.fmt = "%H:%M:%S"
        self.color = "steelblue4"

        self._sound_path = BASE_PATH / config['AppSettings']['sound_path']
        self._start_event_sound = str(self._sound_path / config["AppSettings"]["starting_sound"])
        self._warning_sound = str(self._sound_path / config["AppSettings"]["warning_sound"])
        self._end_event_sound = str(self._sound_path / config["AppSettings"]["ending_sound"])

        self._event_duration = int(config['AppSettings']['event_duration'])
        self._warning_time = int(config['AppSettings']['warning_time'])

        self.timer_running = False
        self.time_now = None
        self.start_time = None
        self.finish_time = None
        self._alarm_id = None

        self.pack()

        # Create application Notebook
        my_notebook = ttk.Notebook(self)

        # Create application frames
        # Create frame for main application.
        self.my_frame1 = ttk.Frame(my_notebook, width=800, height=500, padx=10)
        self.my_frame1.pack(fill="both", expand=1)

        # Create frame to manage configuration options.
        self.my_frame2 = ttk.Frame(my_notebook, width=800, height=300)
        self.my_frame2.pack(fill="both", expand=1)

        my_notebook.pack()

        # create sub frame for "play-sound" buttons
        self.sound_frame = ttk.Frame(self.my_frame1, width=700, height=100)
        self.sound_frame.grid(row=4, column=0, columnspan=4)

        # create sub frame to display times
        self.time_frame = ttk.Frame(
            self.my_frame1, width=600, height=100,
            highlightbackground="silver", highlightthickness=1,
            relief="ridge", padx=10)
        self.time_frame.grid(row=5, column=0, columnspan=3, pady=10)

        my_notebook.add(self.my_frame1, text="App")
        my_notebook.add(self.my_frame2, text="Config")

        # Create Labels
        # Start-time label.
        self.start_time_label = ttk.Label(self.time_frame, font=('Helvetica', 10))
        self.start_time_label.grid(row=0, column=0, padx=40, pady=10)

        # Finish-time (= start_time + duration) label.
        self.finish_time_label = ttk.Label(self.time_frame, font=('Helvetica', 10))
        self.finish_time_label.grid(row=0, column=1, padx=40, pady=10)

        # Current-time label
        self.time_now_label = ttk.Label(self.time_frame, font=('Helvetica', 10))
        self.time_now_label.grid(row=0, column=2, padx=40, pady=10)

        # Remaining-time label ... text to be created later.
        self.remaining_time_label = ttk.Label(self.my_frame1, font=('Helvetica', 80), fg=self.color)
        self.remaining_time_label.grid(row=1, column=0, columnspan=4, pady=20)

        self.create_buttons()
        self.create_config_widgets()
        self.set_timer_display()

    def create_widgets(self):
        my_notebook = ttk.Notebook(self)
        my_notebook.pack()

        self.app_frame = ttk.Frame(my_notebook, width=800, height=500)
        self.settings_frame = ttk.Frame(my_notebook, width=800, height=300)

        self.sound_frame = ttk.Frame(self.settings_frame, width=700, height=100)
        self.time_frame = ttk.Frame(self.settings_frame, width=700, height=300)

        # Sound Settings
        #  Start-sound
        self.start_sound_label = ttk.Label(self.sound_frame, text="Starting Sound:", font=("Arial", 12))
        self.start_sound_label.grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)

        self.start_sound_entry = ttk.Entry(self.sound_frame, width=50)
        self.start_sound_entry.insert(tk.END, self.start_event_sound)
        self.start_sound_entry.grid(row=0, column=1, padx=10, pady=10)

        self.start_sound_button = ttk.Button(
            self.sound_frame, text="Browse", command=self.browse_start_sound)
        self.start_sound_button.grid(row=0, column=2, padx=10, pady=10)
        # Warning-sound
        self.warning_sound_label = ttk.Label(
            self.sound_frame, text="Warning Sound:", font=("Arial", 12))
        self.warning_sound_label.grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)

        self.warning_sound_entry = ttk.Entry(
            self.sound_frame, width=50)
        self.warning_sound_entry.insert(
            tk.END, self.warning_sound)
        self.warning_sound_entry.grid(row=1, column=1, padx=10, pady=10)

        self.warning_sound_button = ttk.Button(
            self.sound_frame, text="Browse", command=self.browse_warning_sound)
        self.warning_sound_button.grid(row=1, column=2, padx=10, pady=10)
        # End-sound
        self.end_sound_label = ttk.Label(
            self.sound_frame, text="Ending Sound:", font=("Arial", 12))
        self.end_sound_label.grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)

        self.end_sound_entry = ttk.Entry(self.sound_frame, width=50)
        self.end_sound_entry.insert(tk.END, self.end_event_sound)
        self.end_sound_entry.grid(row=2, column=1, padx=10, pady=10)

        self.end_sound_button = ttk.Button(self.sound_frame, text="Browse", command=self.browse_end_sound)
        self.end_sound_button.grid(row=2, column=2, padx=10, pady=10)

        self.sound_frame.pack()

        # Timer Settings
        self.timer_frame = ttk.Frame(self.time_frame, width=700, height=100)

        self.timer_label = ttk.Label(self.timer_frame, text="Event Duration (seconds):", font=("Arial", 12))
        self.timer_label.grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)

        self.timer_entry = ttk.Entry(self.timer_frame, width=10)
        self.timer_entry.insert(tk.END, self.event_duration)
        self.timer_entry.grid(row=0, column=1, padx=10, pady=10)

        self.timer_frame.pack()

        self.warning_frame = ttk.Frame(self.time_frame, width=700, height=100)

        self.warning_label = ttk.Label(self.warning_frame, text="Warning Time (seconds):", font=("Arial", 12))
        self.warning_label.grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)

        self.warning_entry = ttk.Entry(self.warning_frame, width=10)
        self.warning_entry.insert(tk.END, self.warning_time)
        self.warning_entry.grid(row=0, column=1, padx=10, pady=10)

        self.warning_frame.pack()
        self.time_frame.pack()

        self.save_button = ttk.Button(self.settings_frame, text="Save Settings", command=self.save_settings)
        self.save_button.pack(side=tk.RIGHT, padx=10, pady=10)

        self.reset_button = ttk.Button(self.settings_frame, text="Reset Settings", command=self.reset_settings)
        self.reset_button.pack(side=tk.RIGHT, padx=10, pady=10)

        my_notebook.add(self.app_frame, text="Application")
        my_notebook.add(self.settings_frame, text="Settings")

        
    def create_buttons(self):
        """Method to create the App buttons and display remaining event-time"""
        # Add Start-button
        start_button = ttk.Button(
            self.my_frame1,
            text="Start Timer", font=("Helvetica", 16),
            command=self.start_timer)
        start_button.grid(row=0, column=0, padx=20, pady=20)

        # Add Stop-button
        stop_button = ttk.Button(
            self.my_frame1,
            text="Stop Timer", font=("Helvetica", 16),
            command=self.stop_timer)
        stop_button.grid(row=0, column=1, padx=20, pady=20, ipadx=20)

        # Add Reset-button
        reset_button = ttk.Button(
            self.my_frame1,
            text="Reset Timer", font=("Helvetica", 16),
            command=self.reset_timer)
        reset_button.grid(row=0, column=2, padx=20, pady=20, ipadx=20)

        # Create "Play-sound" buttons
        sounds = {"start"  : {"sound_track"      : self._start_event_sound,
                              "button_text": "Play\nStart-sound"},
                  "warning": {"sound_track"      : self._warning_sound,
                              "button_text": "Play\nWarning-sound"},
                  "ending" : {"sound_track"      : self._end_event_sound,
                              "button_text": "Play\nFinish-sound"}
                  }

        column = 0
        for v in sounds.values():
            sound_track = v.get("sound_track")
            button_text = v.get("button_text")
            play_sound_button = ttk.Button(
                self.sound_frame,
                text=button_text, font=("Helvetica", 10),
                command=lambda track=sound_track: self.play_audio_thread(track))
            play_sound_button.grid(row=0, column=column, padx=5, pady=10)
            column += 1

        # Stop-sound button
        stop_sound_button = ttk.Button(
            self.sound_frame,
            text="Stop\nAudio", font=("Helvetica", 10), bg="indianred1",
            command=self.stop_audio)
        stop_sound_button.grid(row=0, column=3, padx=5, pady=10, ipadx=20)

        # Quit-button
        quit_button = ttk.Button(
            self.sound_frame,
            text="Quit", font=("Helvetica", 16), bg="red3", fg="white",
            command=self.master.quit)
        quit_button.grid(row=0, column=4, padx=15, pady=10, ipadx=20)

    def start_timer(self):
        """ Start the timer from the 'Start-button """
        self.timer_running = True
        self.set_timer_display()
        self.countdown(self._event_duration)
        self.play_audio_thread(self._start_event_sound)

    def set_timer_display(self):
        """ Start the timer from the 'Start-button """
        # Set text for 'start-time' label.
        self.start_time = datetime.datetime.now()
        self.start_time_label.configure(text=f"Start-time: {self.start_time.strftime(self.fmt)}")
        # Set text for 'finish-time' label.
        self.finish_time = self.start_time + datetime.timedelta(seconds=self._event_duration)
        self.finish_time_label.configure(text=f"Finish-time: {self.finish_time.strftime(self.fmt)}")
        # Set text for 'remaining-time' and 'current-time' labels
        self.update_timer()

    def update_timer(self) -> int:
        """Method to display the passed time to the App screen"""
        # Update 'current-time' label.
        self.time_now = datetime.datetime.now()
        self.time_now_label.configure(text=f"Current-time: {self.time_now.strftime(self.fmt)}")
        # Update the 'remaining-time' label.
        remaining_time = self.get_remaining_time()
        self.remaining_time_label.configure(text=strf_delta(remaining_time))
        return remaining_time

    def get_remaining_time(self) -> int:
        if self.timer_running:
            return (self.finish_time - datetime.datetime.now()).seconds
        else:
            return self._event_duration

    def countdown(self, remaining_time_in_seconds: int):
        """Method that does the actual event countdown"""
        if self.timer_running:
            remaining_time = self.update_timer()
            if remaining_time_in_seconds == self._warning_time:
                self.play_audio_thread(self._warning_sound)
                self.remaining_time_label.configure(fg="red")
            elif remaining_time_in_seconds == 0:
                self.play_audio_thread(self._end_event_sound)
                self.remaining_time_label.configure(text="00:00:00")
                # Stop timer
                self.timer_running = False
            # Update timer
            self._alarm_id = self.master.after(1000, self.countdown, remaining_time)
        else:
            self._alarm_id = self.master.after(1000, self.countdown, remaining_time_in_seconds)

    def stop_timer(self):
        """ Stop the timer via the Stop-button """
        self.timer_running = False
        self.stop_audio()

    def reset_timer(self):
        """Reset the Timer via the Reset-button. """
        self.timer_running = False
        self.remaining_time_label.configure(fg=self.color)
        self.set_timer_display()

    @staticmethod
    def play_audio_thread(sound_track):
        """Method to Play the selected audio sound_track in separate thread to avoid timing issues"""
        playback.load_file(sound_track)
        playback.loop_at_end(False)

        thread1 = Thread(target=playback.play())
        thread1.start()
        # playback.play()

    @staticmethod
    def stop_audio():
        """Method to stop playing the audio"""
        if playback.active:
            playback.stop()

    def create_config_widgets(self):
        """Method to create the configuration widgets"""
        # ## CHANGE EVENT DURATION - default = 1200 secs (20 min * 60).
        grid_row = 2
        config_field = 'event_duration'
        button_text = "Change Event Duration (secs)"
        widget_name = "self.event_duration"
        self.change_timings(grid_row, config_field, button_text, widget_name)

        # # ## CHANGE WARNING TIME - default = 300 secs (5 min * 60).
        grid_row = 3
        config_field = 'warning_time'
        button_text = "Change Warning Time (secs)"
        widget_name = "self.warning_time"
        self.change_timings(grid_row, config_field, button_text, widget_name)

        # ## CHANGE START-EVENT SOUND FILE.
        grid_row = 4
        config_field = "starting_sound"
        button_text = "Change 'Start-event' Sound File"
        widget_name = "self.start_sound_label"
        self.change_sound_files(grid_row, config_field, button_text, widget_name)

        # ## CHANGE WARNING SOUND FILE.
        grid_row = 5
        config_field = "warning_sound"
        button_text = "Change 'Warning' Sound File"
        widget_name = "self.warning_sound_label"
        self.change_sound_files(grid_row, config_field, button_text, widget_name)

        # ## CHANGE END-OF-EVENT SOUND FILE.
        grid_row = 6
        config_field = "ending_sound"
        button_text = "Change 'End-of-event' Sound File"
        widget_name = "self.ending_sound_label"
        self.change_sound_files(grid_row, config_field, button_text, widget_name)

    def change_timings(self, grid_row, config_field, button_text, widget_name):
        """Method to change the event-duration and warning-time"""
        # change event timings
        # Display current setting
        widget_name = ttk.Entry(self.my_frame2, width=30)
        widget_name.grid(row=grid_row, column=1, padx=5, pady=5)
        widget_name.insert(0, f"{config['AppSettings'][config_field]}")

        time_button = ttk.Button(self.my_frame2,
            text=button_text, width=30, anchor="w",
            command=lambda arg1=grid_row, arg2=config_field, arg3=widget_name:
            self.change_duration(arg1, arg2, arg3))
        time_button.grid(row=grid_row, column=0, padx=5, pady=5)


    def change_duration(self, grid_row, config_field, widget_name):
        """Method to save changes to config.ini and display updated values"""
        duration = widget_name.get()
        # Update configuration file
        save_config(CONFIG_FILE, config, "AppSettings", config_field, duration)
        # Display changed value
        widget_name = ttk.Label(
            self.my_frame2,
            text=f"Value changed to {config['AppSettings'][config_field]}",
            anchor="w", width=30)
        widget_name.grid(row=grid_row, column=2, padx=5, pady=5)
        # reset timings in self
        self._event_duration = int(config['AppSettings']['event_duration'])
        self._warning_time = int(config['AppSettings']['warning_time'])

        # Set timer display
        self.update_timer()

    def change_sound_files(self, grid_row, config_field, button_text, widget_name):
        """Method to change the "sound" files"""
        # Display current setting
        widget_name = ttk.Entry(self.my_frame2, width=30)
        widget_name.grid(row=grid_row, column=1, padx=5, pady=5)
        widget_name.insert(0, f"{config['AppSettings'][config_field]}")

        change_sound_button = ttk.Button(self.my_frame2, text=button_text, width=30, anchor="w",
            command=lambda arg1=config_field, widget=widget_name:
            self.get_new_sound_file(arg1, widget)
        )
        change_sound_button.grid(row=grid_row, column=0, padx=5, pady=5)

    def get_new_sound_file(self, config_field, widget):
        """Method to select and save the selected sound file"""
        filename = filedialog.askopenfilename(
            initialdir=str(self._sound_path),
            title="Select Sound File",
            filetypes=(("Sound Files", "*.mp3"), ("All Files", "*.*"),)
        )

        field = str(Path(filename).name)
        # update config file
        save_config(CONFIG_FILE, config, 'AppSettings', config_field, field)
        # refresh sound files in self
        self._start_event_sound = str(Path(self._sound_path, config["AppSettings"]["starting_sound"]))
        self._warning_sound = str(Path(self._sound_path, config["AppSettings"]["warning_sound"]))
        self._end_event_sound = str(Path(self._sound_path, config["AppSettings"]["ending_sound"]))

        # refresh screens
        self.display_current_sound_file(config_field, widget)

    # @staticmethod
    def display_current_sound_file(self, config_field, widget):
        """Method to display the selected sound files"""
        widget.delete(0, "end")
        widget.insert(0, f"{config['AppSettings'][config_field]}")


class App(tk.Tk):
    def __init__(self):
        super(App, self).__init__()
        self.config = config
        self.base_path = BASE_PATH
        self.title(config['AppSettings']["app_title"])
        self.geometry(config['AppSettings']["app_geometry"])
        self.iconbitmap(str(self.base_path / config['AppSettings']["app_iconbitmap"]))


if __name__ == "__main__":
    playback = Playback()
    config = read_config(CONFIG_FILE)
    app = App()
    EventTimer(app)
    app.mainloop()
