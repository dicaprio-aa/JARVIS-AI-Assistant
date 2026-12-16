"""Camera-centred J.A.R.V.I.S interface with an optional local hand gesture."""
import math
import queue
import time
import tkinter as tk
from pathlib import Path
from .app import JarvisApp, BG, PANEL, PANEL_2, BORDER, TEAL, MUTED, WHITE
from .clap import ClapDetector
from . import pc_control

MODEL = Path(__file__).resolve().parent.parent / 'models' / 'hand_landmarker.task'

class VideoJarvis(JarvisApp):
    def __init__(self, root):
        self.camera = None
        self.landmarker = None
        self.camera_running = False
        self.last_pinch = 0.0
        self.was_pinched = False
        self.panel_visible = True
        self.frame_count = 0
        self.hand_mouse_enabled = False
        self.last_mouse_click = 0.0
        self.cursor_xy = None
        self.camera_image = None
        self.clap_enabled = False
        self.clap_events = queue.Queue()
        self.clap_detector = ClapDetector(self.clap_events.put)
        self.clap_rearm_at = 0.0
        super().__init__(root)
        self.root.title('J.A.R.V.I.S | Vision Interface')
        self.root.after(300, self._poll_clap)

    def _build(self):
        self.root.configure(bg='#030b16')
        header = tk.Frame(self.root, bg='#030b16'); header.pack(fill='x', padx=18, pady=(12, 6))
        tk.Label(header, text='J.A.R.V.I.S', bg='#030b16', fg=TEAL, font=('Segoe UI', 19, 'bold')).pack(side='left')
        self.status_text = tk.StringVar(value='CHECKING AI...')
        tk.Label(header, textvariable=self.status_text, bg='#030b16', fg=TEAL, font=('Segoe UI', 9, 'bold')).pack(side='right')
        shell = tk.Frame(self.root, bg='#030b16'); shell.pack(fill='both', expand=True, padx=18, pady=(0, 16))
        shell.grid_columnconfigure(0, weight=3, minsize=390); shell.grid_columnconfigure(1, weight=2, minsize=300)
        shell.grid_rowconfigure(0, weight=1)
        vision = tk.Frame(shell, bg='#071522', highlightbackground='#186279', highlightthickness=1)
        vision.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        top = tk.Frame(vision, bg='#071522'); top.pack(fill='x', padx=12, pady=8)
        tk.Label(top, text='VISION INTERFACE  //  LOCAL CAMERA', fg=TEAL, bg='#071522', font=('Segoe UI', 9, 'bold')).pack(side='left')
        self.camera_button = self._button(top, 'START CAMERA', self.toggle_camera, padx=9, pady=4); self.camera_button.pack(side='right')
        self.clap_button = self._button(top, 'CLAP: OFF', self.toggle_clap, padx=9, pady=4); self.clap_button.pack(side='right', padx=5)
        self.hand_button = self._button(top, 'HAND MOUSE: OFF', self.toggle_hand_mouse, padx=9, pady=4); self.hand_button.pack(side='right', padx=5)
        self.root.bind('<Escape>', self.disable_hand_mouse)
        bottom = tk.Frame(vision, bg='#071522'); bottom.pack(side='bottom', fill='x', padx=12, pady=10)
        tk.Label(bottom, text='HAND MOUSE ON: POINT TO MOVE • PINCH TO CLICK • ESC TO STOP', bg='#071522', fg=MUTED, font=('Segoe UI', 8)).pack()
        self.video_area = tk.Frame(vision, bg='#030b16'); self.video_area.pack(fill='both', expand=True, padx=10)
        self.video_label = tk.Label(self.video_area, text='CAMERA OFF\n\nPress START CAMERA to begin', fg='#52c4d7', bg='#030b16', font=('Segoe UI', 13))
        self.video_label.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.overlay = tk.Label(self.video_area, text='SYSTEM ONLINE\n\nLOCAL AI   •   VOICE\n\nPINCH TO HIDE / SHOW', justify='left', fg='#9df8fb', bg='#102b3b', font=('Segoe UI', 10), padx=14, pady=12, highlightbackground=TEAL, highlightthickness=1)
        self.overlay.place(relx=.72, rely=.08, relwidth=.26)
        right = tk.Frame(shell, bg=PANEL, highlightbackground=BORDER, highlightthickness=1); right.grid(row=0,column=1,sticky='nsew',padx=(8,0))
        right.grid_rowconfigure(1,weight=1); right.grid_columnconfigure(0,weight=1)
        title = tk.Frame(right,bg=PANEL); title.grid(row=0,column=0,sticky='ew',padx=14,pady=10)
        self._label(title,'CONVERSATION',11,WHITE,font=('Segoe UI',11,'bold')).pack(side='left')
        self.clear_button=self._button(title,'CLEAR',self.clear,padx=8,pady=4); self.clear_button.pack(side='right')
        wrap=tk.Frame(right,bg=PANEL); wrap.grid(row=1,column=0,sticky='nsew',padx=14,pady=6)
        self.chat_box=tk.Text(wrap,bg=PANEL,fg=WHITE,bd=0,relief='flat',wrap='word',font=('Segoe UI',10),state='disabled',highlightthickness=0)
        scroll=tk.Scrollbar(wrap,command=self.chat_box.yview); self.chat_box.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); self.chat_box.pack(fill='both',expand=True)
        self.chat_box.tag_configure('role_user',foreground='#95acbd',font=('Segoe UI',9,'bold'))
        self.chat_box.tag_configure('role_assistant',foreground=TEAL,font=('Segoe UI',9,'bold'))
        self.chat_box.tag_configure('role_system',foreground='#e2bf7c',font=('Segoe UI',9,'bold'))
        self.chat_box.tag_configure('body',foreground=WHITE,spacing3=6)
        controls=tk.Frame(right,bg=PANEL); controls.grid(row=2,column=0,sticky='ew',padx=14,pady=(0,12)); controls.grid_columnconfigure(0,weight=1)
        self.state_text=tk.StringVar(value='READY WHEN YOU ARE')
        tk.Label(controls,textvariable=self.state_text,bg=PANEL,fg=TEAL,font=('Segoe UI',8)).grid(row=0,column=0,columnspan=3,sticky='w',pady=3)
        self.mic_button=self._button(controls,'TALK',self.toggle_microphone,padx=8,pady=5); self.mic_button.grid(row=1,column=0,sticky='w')
        self.sound_button=self._button(controls,'VOICE: ON',self.toggle_sound,padx=8,pady=5); self.sound_button.grid(row=1,column=1,sticky='w',padx=4)
        self.entry=tk.Entry(controls,bg=PANEL_2,fg=WHITE,insertbackground=TEAL,bd=0,font=('Segoe UI',11)); self.entry.grid(row=2,column=0,columnspan=2,sticky='ew',ipady=9,pady=(8,0)); self.entry.bind('<Return>',self.submit_entry)
        self.send_button=self._button(controls,'SEND',self.submit_entry,accent=True,padx=9,pady=6); self.send_button.grid(row=2,column=2,padx=(5,0),pady=(8,0))

    def _animate_orb(self):
        pass

    def toggle_clap(self):
        self.clap_enabled = not self.clap_enabled
        self.clap_button.configure(text='CLAP: ON' if self.clap_enabled else 'CLAP: OFF')
        if not self.clap_enabled:
            self.clap_detector.stop()

    def toggle_microphone(self):
        if self.mode != 'listening':
            self.clap_detector.stop()
            self.clap_rearm_at = time.monotonic() + 3
        super().toggle_microphone()

    def _send(self, message):
        self.clap_detector.stop()
        self.clap_rearm_at = time.monotonic() + 3
        command = pc_control.parse_command(message)
        if command is None:
            super()._send(message)
            return
        self.speaker.stop()
        self._add_message('YOU', message)
        if command[0] in {'hotkey', 'type'}:
            self.mode = 'thinking'; self._refresh_controls()
            self._add_message('SYSTEM', 'Switch to the target window now. Sending the key in 3 seconds.')
            self.root.after(3000, lambda: self._execute_control(command))
        else:
            self._execute_control(command)

    def _execute_control(self, command):
        try:
            if command[0] == 'type':
                self.root.clipboard_clear()
                self.root.clipboard_append(command[1])
                self.root.update()
                pc_control.send_keys((0x11, 0x56))
                reply = 'Pasted the requested text.'
            elif command[0] in {'file_picker', 'folder_picker'}:
                import os
                from tkinter import filedialog
                selected = (filedialog.askopenfilename() if command[0] == 'file_picker'
                            else filedialog.askdirectory())
                if selected:
                    os.startfile(selected)
                    reply = 'Opening your selection.'
                else:
                    reply = 'No item selected.'
            else:
                reply = pc_control.execute(command)
            self._add_message('J.A.R.V.I.S', reply)
            if self.sound_on: self.speaker.speak(reply)
        except Exception as exc:
            self._add_message('SYSTEM', 'PC control could not complete: ' + str(exc))
        finally:
            self.mode = None; self._refresh_controls()
            self.state_text.set('READY WHEN YOU ARE')

    def toggle_hand_mouse(self):
        if not self.camera_running:
            self._add_message('SYSTEM', 'Start the camera before enabling hand mouse.')
            return
        self.hand_mouse_enabled = not self.hand_mouse_enabled
        self.hand_button.configure(text='HAND MOUSE: ON' if self.hand_mouse_enabled else 'HAND MOUSE: OFF')
        self.was_pinched = False
        if self.hand_mouse_enabled:
            self._add_message('SYSTEM', 'Hand mouse enabled. Point with your index finger; pinch to click. Press Esc to stop.')

    def disable_hand_mouse(self, event=None):
        self.hand_mouse_enabled = False
        self.cursor_xy = None
        if hasattr(self, 'hand_button'): self.hand_button.configure(text='HAND MOUSE: OFF')

    def _move_mouse(self, finger):
        import ctypes, sys
        if sys.platform != 'win32': return
        user32 = ctypes.windll.user32
        width, height = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        # Restrict active camera area and smooth motion to reduce shaking.
        x = min(max((finger.x - .1) / .8, 0), 1) * (width - 1)
        y = min(max((finger.y - .1) / .8, 0), 1) * (height - 1)
        if self.cursor_xy is not None:
            x = .35 * x + .65 * self.cursor_xy[0]
            y = .35 * y + .65 * self.cursor_xy[1]
        self.cursor_xy = (x, y)
        user32.SetCursorPos(round(x), round(y))

    def _click_mouse(self):
        import ctypes, sys
        if sys.platform == 'win32':
            user32 = ctypes.windll.user32
            user32.mouse_event(0x0002, 0, 0, 0, 0)
            user32.mouse_event(0x0004, 0, 0, 0, 0)

    def _poll_clap(self):
        if self.closed:
            return
        try:
            while True:
                kind, detail = self.clap_events.get_nowait()
                if kind == 'error':
                    self.clap_enabled = False
                    self.clap_button.configure(text='CLAP: OFF')
                    self._add_message('SYSTEM', 'Clap detection could not start: ' + detail)
                elif kind == 'clap' and self.clap_enabled and not self.mode:
                    self.state_text.set('CLAP DETECTED')
                    self.toggle_microphone()
        except queue.Empty:
            pass
        with self.speaker._lock:
            process = self.speaker._process
            speaking = process is not None and process.poll() is None
        if self.clap_enabled and not self.mode and not speaking and time.monotonic() >= self.clap_rearm_at:
            self.clap_detector.start()
        self.root.after(300, self._poll_clap)

    def toggle_camera(self):
        if self.camera_running:
            self.stop_camera(); return
        try:
            import cv2
            import mediapipe as mp
            from PIL import Image, ImageTk
            if not MODEL.is_file(): raise RuntimeError('Hand model missing. Run setup_video.bat first.')
            self.cv2, self.mp, self.Image, self.ImageTk = cv2, mp, Image, ImageTk
            opts=mp.tasks.vision.HandLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),running_mode=mp.tasks.vision.RunningMode.IMAGE,num_hands=1)
            self.landmarker=mp.tasks.vision.HandLandmarker.create_from_options(opts)
            self.camera=cv2.VideoCapture(0, cv2.CAP_DSHOW if __import__('sys').platform == 'win32' else cv2.CAP_ANY)
            if not self.camera.isOpened(): raise RuntimeError('Cannot open the default camera. Check Windows camera permissions.')
            self.camera_running=True; self.camera_button.configure(text='STOP CAMERA'); self.camera_loop()
        except Exception as e:
            self.stop_camera(); self._add_message('SYSTEM', f'Camera could not start: {e}')

    def camera_loop(self):
        if not self.camera_running: return
        ok, frame=self.camera.read()
        if not ok:
            self.stop_camera(); self._add_message('SYSTEM','Camera stopped. Check your camera connection.'); return
        try:
            if self.hand_mouse_enabled:
                import ctypes, sys
                if sys.platform == 'win32' and ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
                    self.disable_hand_mouse()
            cv2=self.cv2; frame=cv2.flip(frame,1); rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
            self.frame_count+=1
            if self.frame_count % 3 == 0:
                result=self.landmarker.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=rgb))
                if result.hand_landmarks:
                    hand=result.hand_landmarks[0]; a,b=hand[4],hand[8]
                    distance=math.hypot(a.x-b.x,a.y-b.y)
                    pinched=distance < .055
                    if self.hand_mouse_enabled:
                        self._move_mouse(hand[8])
                        if pinched and not self.was_pinched and time.monotonic()-self.last_mouse_click>1.2:
                            self.last_mouse_click=time.monotonic(); self._click_mouse()
                    elif pinched and not self.was_pinched and time.monotonic()-self.last_pinch>1.2:
                        self.last_pinch=time.monotonic(); self.panel_visible=not self.panel_visible
                        if self.panel_visible: self.overlay.place(relx=.72,rely=.08,relwidth=.26)
                        else: self.overlay.place_forget()
                    self.was_pinched=pinched
                else: self.was_pinched=False
            width=max(self.video_area.winfo_width(),1); height=max(self.video_area.winfo_height(),1)
            im=self.Image.fromarray(rgb); im.thumbnail((width,height))
            self.camera_image=self.ImageTk.PhotoImage(im); self.video_label.configure(image=self.camera_image,text='')
            self.root.after(35,self.camera_loop)
        except Exception as e:
            self.stop_camera(); self._add_message('SYSTEM',f'Camera error: {e}')

    def stop_camera(self):
        self.disable_hand_mouse()
        self.camera_running=False
        if self.camera is not None: self.camera.release(); self.camera=None
        if self.landmarker is not None: self.landmarker.close(); self.landmarker=None
        if hasattr(self,'camera_button'): self.camera_button.configure(text='START CAMERA')
        if hasattr(self,'video_label'): self.video_label.configure(image='',text='CAMERA OFF\n\nPress START CAMERA to begin')
        self.camera_image=None

    def close(self):
        self.clap_enabled=False; self.clap_detector.stop(); self.stop_camera(); super().close()

def main():
    root=tk.Tk(); VideoJarvis(root); root.mainloop()
