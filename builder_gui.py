"""Windows front end for the portable HyperBowl builder."""
import contextlib
import ctypes
import os
from pathlib import Path
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from build import build

HOME = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
WRAPPER = 'dgVoodoo2_87_8.zip'
FIELDS = [
    ('Microsoft Plus! Edition', 'Game folder, disc drive, ISO or patched ZIP', '*.iso *.zip'),
    ('Arcade Edition', 'Game folder, disc drive, ISO, ZIP or HyperSetup-111d.exe', '*.iso *.zip *.exe'),
    ('dgVoodoo wrapper', 'Select the original dgVoodoo2_87_8.zip archive', '*.zip'),
    ('Output folder', 'Choose a parent folder. The builder creates HyperBowl inside it.', None),
]


class Progress:
    def __init__(self, events):
        self.events = events

    def write(self, text):
        if text.strip():
            self.events.put(('status', text.strip()))
        return len(text)

    def flush(self):
        pass


class Window:
    def __init__(self, root):
        self.root = root
        root.title('HyperBowl Builder')
        root.configure(bg='#f3f5fa')
        root.resizable(True, False)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.events = queue.Queue()
        self.running = False
        self.controls = []
        self.paths = []
        self.destination = None
        bar = tk.Frame(root, bg='#132745', padx=26, pady=18)
        bar.pack(fill='x')
        tk.Label(bar, text='HyperBowl Builder', fg='white', bg='#132745',
                 font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        tk.Label(bar, text='Create a portable game from your Plus and Arcade editions.',
                 fg='#c9def8', bg='#132745', font=('Segoe UI', 10)).pack(anchor='w')
        body = tk.Frame(root, bg='#f3f5fa', padx=26, pady=12)
        body.pack(fill='both', expand=True)
        body.columnconfigure(0, weight=1)
        local = HOME/WRAPPER
        for i, (name, help_text, types) in enumerate(FIELDS):
            label = tk.Frame(body, bg='#f3f5fa')
            label.grid(row=2*i, column=0, columnspan=3, sticky='ew', pady=(8,4))
            tk.Label(label, text=name, font=('Segoe UI',10,'bold'), fg='#132745',
                     bg='#f3f5fa').pack(side='left')
            tk.Label(label, text=help_text, font=('Segoe UI',9), fg='#445672',
                     bg='#f3f5fa').pack(side='left', padx=10)
            path = tk.StringVar(value=str(local) if i==2 and local.is_file() else
                                str(HOME/'HyperBowl') if i==3 else '')
            self.paths.append(path)
            entry = ttk.Entry(body, textvariable=path, width=54, font=('Segoe UI',10))
            entry.grid(row=2*i+1, column=0, sticky='ew', ipady=3)
            self.controls.append(entry)
            labels = ['File...', 'Folder / disc...'] if i<2 else ['Browse...']
            for j, text in enumerate(labels):
                button = ttk.Button(body, text=text, command=lambda n=i, k=j: self.pick(n,k))
                button.grid(row=2*i+1, column=j+1, columnspan=1 if i<2 else 2,
                            sticky='nsew', padx=(6,0))
                self.controls.append(button)
        self.realtime = tk.BooleanVar(value=False)
        timing = ttk.Checkbutton(body, variable=self.realtime,
                                 text='Use real-time game clock (1.00×) instead of classic timing (1.06×)')
        timing.grid(row=8,column=0,columnspan=3,sticky='w',pady=(18,12))
        self.controls.append(timing)
        self.status = tk.StringVar(value='Using one disc drive? Select it twice and insert the Plus disc first.')
        tk.Label(body,textvariable=self.status,fg='#243e60',bg='#f3f5fa',
                 font=('Segoe UI',9),anchor='w',justify='left',wraplength=580).grid(
                     row=9,column=0,columnspan=3,sticky='ew')
        track = tk.Frame(body, height=10, bg='#f3f5fa')
        track.grid(row=10,column=0,columnspan=3,sticky='ew',pady=(8,14))
        self.progress = ttk.Progressbar(track,mode='indeterminate')
        self.open_button = ttk.Button(body,text='Open game folder',state='disabled',
                                      command=lambda: os.startfile(self.destination))
        self.open_button.grid(row=11,column=0,sticky='w')
        self.start = ttk.Button(body,text='Build game',command=self.begin)
        self.start.grid(row=11,column=1,columnspan=2,sticky='ew',padx=(6,0),ipady=4)
        self.controls.append(self.start)
        self.controls[0].focus_set()
        root.after(100,self.poll)

    def close(self):
        if self.running:
            messagebox.showinfo('Build in progress','Please wait for the build to finish.',parent=self.root)
        else:
            self.root.destroy()

    def pick(self,i,k):
        name,_,types = FIELDS[i]
        if i==3 or k:
            result = filedialog.askdirectory(parent=self.root, title='Choose parent folder' if i==3 else name)
            if result and i==3:
                result = str(Path(result)/'HyperBowl')
        else:
            result = filedialog.askopenfilename(parent=self.root,title=name,
                filetypes=[('Supported files',types),('All files','*.*')])
        if result:
            self.paths[i].set(str(Path(result)))

    def begin(self):
        raw = [v.get().strip().strip('"') for v in self.paths]
        try:
            for value,(name,_,_) in zip(raw,FIELDS):
                if not value:
                    raise ValueError('Select a path for '+name+'.')
            paths = tuple(Path(v).resolve() for v in raw)
            if paths[3].exists():
                raise ValueError('The output already exists. Enter a new folder name to keep existing files safe.')
        except (ValueError,OSError) as exc:
            messagebox.showerror('Check your paths',str(exc),parent=self.root)
            return
        self.running = True
        for w in self.controls+[self.open_button]:
            w.configure(state='disabled')
        self.progress.place(x=0,y=0,relwidth=1,relheight=1)
        self.progress.start(20)
        self.status.set('Checking the selected files...')
        clock = 'realtime' if self.realtime.get() else 'classic'
        threading.Thread(target=self.worker,args=(paths,clock)).start()

    def worker(self,paths,clock='classic'):
        def swap():
            reply = queue.Queue()
            self.events.put(('swap',reply))
            if not reply.get():
                raise ValueError('Disc swap cancelled. No game was created.')
        try:
            with contextlib.redirect_stdout(Progress(self.events)):
                build(*paths,swap=swap,clock=clock)
        except (Exception,SystemExit) as exc:
            self.events.put(('error', str(exc) or 'Input check failed. Verify the source editions.'))
        else:
            self.events.put(('done',paths[-1]))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind=='status':
                self.status.set(value)
            elif kind=='swap':
                value.put(messagebox.askokcancel('Insert Arcade disc',
                    'The Plus files are ready. Insert the Arcade disc in the same drive, wait for Windows to recognise it, then click OK.',parent=self.root))
            else:
                self.running = False
                self.progress.stop()
                self.progress.place_forget()
                for w in self.controls:
                    w.configure(state='normal')
                if kind=='done':
                    self.destination = value
                    self.open_button.configure(state='normal')
                    self.status.set('Build complete. Open the game folder and run Hyperbowl.exe.')
                else:
                    self.status.set('Build stopped. Check the inputs and try again.')
                    messagebox.showerror('Build failed', value, parent=self.root)
        self.root.after(100,self.poll)


if __name__=='__main__':
    ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    window = Window(root)
    # Optional unattended builds use the same worker as the Build game button.
    if sys.argv[1:2] == ['--build']:
        root.withdraw()
        if len(sys.argv) != 6:
            sys.exit(2)
        paths = tuple(Path(v).resolve() for v in sys.argv[2:])
        if paths[0] == paths[1] == Path(paths[0].anchor):
            sys.exit(2)  # A disc swap requires the interactive window.
        window.worker(paths)
        root.destroy()
        while not window.events.empty():
            kind, value = window.events.get()
            if kind == 'error':
                from tempfile import NamedTemporaryFile
                with NamedTemporaryFile(mode='w',prefix='HyperBowl-build-',suffix='.log',
                                        encoding='utf8',delete=False) as log:
                    print(value,file=log)
                    print(log.name, file=sys.stderr) if sys.stderr else None
                sys.exit(1)
        sys.exit(0)
    root.mainloop()
