import sys,threading,os
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pack import install
BUNDLE=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path.cwd()
root=tk.Tk();root.title('Silabs Video Studio — Offline Setup');root.geometry('650x250');p=ttk.Frame(root,padding=20);p.pack(fill='both',expand=True)
label=tk.StringVar(value='Place manifest.json and all Silabs-*.bin files alongside Setup.exe.');ttk.Label(p,textvariable=label,wraplength=595).pack(anchor='w',pady=10)
path=tk.StringVar(value=str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'Silabs Video Studio'))
row=ttk.Frame(p);row.pack(fill='x');ttk.Entry(row,textvariable=path).pack(side='left',fill='x',expand=True)
def browse():
    a=filedialog.askdirectory();
    if a:path.set(str(Path(a)/'Silabs Video Studio'))
ttk.Button(row,text='Browse',command=browse).pack(side='right')
def start():
    dest=Path(path.get());button.configure(state='disabled')
    def progress(s):root.after(0,lambda:label.set(s))
    def run():
        try:install(BUNDLE,dest,progress); root.after(0,lambda:done(dest))
        except Exception as e:root.after(0,lambda msg=str(e):failed(msg))
    threading.Thread(target=run,daemon=True).start()
def done(dest):
    label.set('Installation complete. All files verified.');messagebox.showinfo('Installed','Open SilabsVideoStudio.exe inside '+str(dest));
    if hasattr(os,'startfile'):os.startfile(dest)
def failed(msg):label.set(msg);button.configure(state='normal')
button=ttk.Button(p,text='Install offline',command=start);button.pack(pady=16);root.mainloop()

