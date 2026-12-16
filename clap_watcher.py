"""Keep a small visible/minimizable clap watcher open to launch J.A.R.V.I.S."""
from pathlib import Path
import queue
import subprocess
import sys
import time
import tkinter as tk
from jarvis.clap import ClapDetector

ROOT = Path(__file__).resolve().parent

class Watcher:
    def __init__(self, root):
        self.root = root
        self.root.title('J.A.R.V.I.S | Clap Launcher')
        self.root.geometry('390x230')
        self.root.resizable(False, False)
        self.root.configure(bg='#071522')
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.events = queue.Queue()
        self.detector = ClapDetector(self.events.put)
        self.process = None
        self.enabled = True
        self.closed = False
        self.rearm_at = 0
        self.status = tk.StringVar(value='STARTING MICROPHONE...')
        tk.Label(root,text='CLAP TO OPEN J.A.R.V.I.S',bg='#071522',fg='#5ee7ea',font=('Segoe UI',14,'bold')).pack(pady=(20,8))
        tk.Label(root,textvariable=self.status,bg='#071522',fg='#e4f1f6',font=('Segoe UI',10,'bold'),wraplength=350).pack(pady=4)
        tk.Label(root,text='Keep this window open or minimized.\nClap once to open the assistant.',bg='#071522',fg='#93aabc',font=('Segoe UI',9)).pack(pady=6)
        row=tk.Frame(root,bg='#071522'); row.pack(pady=12)
        self.pause_btn=tk.Button(row,text='PAUSE',command=self.toggle,bg='#163243',fg='white',relief='flat',padx=15,pady=7)
        self.pause_btn.pack(side='left',padx=5)
        tk.Button(row,text='MINIMIZE',command=root.iconify,bg='#163243',fg='white',relief='flat',padx=15,pady=7).pack(side='left',padx=5)
        tk.Button(row,text='OPEN NOW',command=self.launch,bg='#5ee7ea',fg='#071522',relief='flat',padx=15,pady=7).pack(side='left',padx=5)
        self.root.after(200,self.tick)

    def launch(self):
        if self.process is not None and self.process.poll() is None:
            return
        self.detector.stop()  # release the microphone before the assistant starts
        script=ROOT/'video_main.py'
        if not script.is_file():
            self.enabled=False
            self.pause_btn.configure(text='RESUME')
            self.status.set('video_main.py not found. Copy this update to JARVIS_Step_1.')
            return
        try:
            self.process=subprocess.Popen([sys.executable,str(script)],cwd=str(ROOT))
            self.status.set('J.A.R.V.I.S OPEN  •  LISTENER PAUSED')
        except OSError as exc:
            self.enabled=False
            self.pause_btn.configure(text='RESUME')
            self.status.set('Could not open J.A.R.V.I.S: '+str(exc))

    def toggle(self):
        self.enabled=not self.enabled
        self.pause_btn.configure(text='PAUSE' if self.enabled else 'RESUME')
        if not self.enabled:
            self.detector.stop()
            self.status.set('LISTENING PAUSED')
        else:
            self.rearm_at=time.monotonic()+1
            self.status.set('STARTING MICROPHONE...')

    def tick(self):
        if self.closed:
            return
        try:
            while True:
                kind, detail=self.events.get_nowait()
                if kind=='error':
                    self.enabled=False
                    self.pause_btn.configure(text='RESUME')
                    self.status.set('MICROPHONE ERROR: '+detail)
                elif kind=='clap' and self.enabled:
                    self.launch()
        except queue.Empty:
            pass
        if self.process is not None and self.process.poll() is not None:
            self.process=None
            self.rearm_at=time.monotonic()+2
        if self.enabled and self.process is None and time.monotonic()>=self.rearm_at:
            self.detector.start()
            self.status.set('LISTENING FOR A CLAP')
        elif self.enabled and self.process is not None:
            self.status.set('J.A.R.V.I.S OPEN  •  LISTENER PAUSED')
        self.root.after(250,self.tick)

    def close(self):
        self.closed=True
        self.detector.stop()
        self.root.destroy()

if __name__=='__main__':
    window=tk.Tk()
    Watcher(window)
    window.mainloop()
