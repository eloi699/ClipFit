import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog
from pathlib import Path
from engine import compress, LIMIT

root = tk.Tk()
root.title('ClipFit')
root.resizable(False, False)
bg, white, muted, accent = '#141620', '#f7f8ff', '#abb2c9', '#86f0cd'
root.configure(bg=bg)
font = 'Helvetica' if sys.platform == 'darwin' else 'Segoe UI'
panel = tk.Frame(root, bg=bg, padx=32, pady=28)
panel.pack()
events = queue.Queue()
stop = threading.Event()


def label(text, size, color, bold=False):
    item = tk.Label(panel, text=text, bg=bg, fg=color, wraplength=410,
                    font=(font, size, 'bold' if bold else 'normal'))
    item.pack(pady=5)
    return item


def worker(src, dst):
    try:
        compress(src, dst, stop, lambda msg, p: events.put((msg, p)))
        events.put((dst, None))
    except InterruptedError:
        events.put(('Cancelado', None))
    except Exception as exc:
        events.put((str(exc), None))


def show_file(path):
    if sys.platform == 'darwin':
        subprocess.Popen(['open','-R',str(path)])
    else:
        os.startfile(path.parent)


def choose():
    name = filedialog.askopenfilename(title='Elige un vídeo')
    if not name:
        return
    src = Path(name)
    reveal.pack_forget()
    bar.coords(fill, 0,0,0,6)
    if src.stat().st_size <= LIMIT:
        status.config(text='Tu archivo ya cabe en 20 MB.')
        return
    dst = src.with_name(src.stem + ' - 20 MB.mp4')
    i = 2
    while dst.exists():
        dst = src.with_name(f'{src.stem} - 20 MB ({i}).mp4')
        i += 1
    stop.clear()
    button.config(text='Cancelar')
    button.command = stop.set
    status.config(text='Analizando vídeo…')
    threading.Thread(target=worker, args=(src,dst), daemon=True).start()
    root.after(80, poll)


def poll():
    while not events.empty():
        msg, p = events.get()
        if p is None:
            button.config(text='Elegir otro vídeo')
            button.command = choose
            success = isinstance(msg, Path)
            bar.coords(fill,0,0,410 if success else 0,6)
            status.config(text='Listo · 20 MB exactos' if success else msg)
            if success:
                reveal.command = lambda: show_file(msg)
                reveal.pack(pady=(12,0))
            return
        status.config(text=f'{msg} · {int(p)} %')
        bar.coords(fill,0,0,4.1*p,6)
    root.after(80, poll)


label('C L I P F I T', 12, accent, True)
label('Tu vídeo en 20 MB', 29, white, True)
label('El MP4 se guardará junto al original.', 14, muted)
bar = tk.Canvas(panel,width=410,height=6,bg='#303444',highlightthickness=0)
bar.pack(pady=(26,8))
fill = bar.create_rectangle(0,0,0,6,fill=accent,outline='')
status = label('Todo se procesa en tu equipo.', 13, white)


def action(text, command, color, ink):
    btn = tk.Label(panel,text=text,bg=color,fg=ink,pady=13,cursor='hand2',
                   font=(font,15,'bold'),takefocus=True)
    btn.command = command
    for event in ('<Button-1>','<Return>','<space>'):
        btn.bind(event,lambda e: btn.command())
    return btn


button = action('Elegir vídeo', choose, accent, bg)
button.pack(fill='x',pady=(16,0))
reveal = action('  Mostrar en carpeta  ',None,'#303444',white)
root.mainloop()
