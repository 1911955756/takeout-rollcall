"""Takeout Rollcall: local ZIP set audit for trusted Google Takeout downloads."""
import argparse
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

NAME = re.compile(r'takeout-(\d{8}T\d{6}Z)-(\d{3,})(?: ?\((\d+)\))?\.zip', re.I)

def check(folder, expected=None, emit=print):
    if expected is not None and not 1 <= expected <= 100000:
        raise ValueError("Expected count must be 1 to 100000")
    groups = {}
    issues = 0
    for p in sorted(Path(folder).iterdir()):
        if not p.name.lower().startswith('takeout'):
            continue
        m = NAME.fullmatch(p.name)
        if not m or p.is_symlink() or not p.is_file():
            emit("Review unsupported or partial item: " + ascii(p.name))
            issues += 1
            continue
        stamp, number, copy = m.groups()
        try:
            datetime.strptime(stamp.upper(), '%Y%m%dT%H%M%SZ')
            n = int(number)
            if not 1 <= n <= 100000:
                raise ValueError()
        except ValueError:
            emit("Invalid date or number: " + ascii(p.name))
            issues += 1
            continue
        group = groups.setdefault(stamp.upper(), {})
        if copy or n in group:
            emit("Review duplicate or renamed part: " + ascii(p.name))
            issues += 1
        group[n] = group.get(n, 0) + 1
        emit("Reading " + ascii(p.name))
        try:
            with zipfile.ZipFile(p) as z:
                entries = z.infolist()
                if not any(i.filename.startswith('Takeout/') and not i.is_dir() for i in entries):
                    raise ValueError("No Takeout payload")
                for entry in entries:
                    with z.open(entry) as stream:
                        while stream.read(1024 * 1024):
                            pass
                emit("  Read OK: %d entries" % len(entries))
        except Exception as e:
            emit("  Unable to verify: " + type(e).__name__)
            issues += 1
    if len(groups) != 1:
        emit("Expected one export per folder. Recognized %d." % len(groups))
        issues += 1
    for stamp, parts in groups.items():
        limit = expected if expected and len(groups)==1 else max(parts)
        missing = sorted(set(range(1,limit+1))-parts.keys())
        if missing:
            emit(stamp + " missing (%d): " % len(missing) + ', '.join(map(str,missing[:50])))
            issues += 1
        if max(parts)>limit:
            emit("Unexpected part number above supplied count.")
            issues += 1
    if issues:
        emit("REVIEW: %d issue(s). Keep your originals." % issues)
        return 1
    if expected is None:
        emit("UNCONFIRMED: supply the part count to detect missing final ZIPs.")
        return 2
    emit("PASS: supplied count, numbering and ZIP reads only. Keep your originals.")
    return 0

def gui():
    import tkinter as tk
    from tkinter import filedialog, simpledialog, messagebox
    import threading, queue
    root = tk.Tk()
    root.title("Takeout Rollcall")
    tk.Label(root,text="Check one Google Takeout export",font=("Helvetica",19,"bold")).pack(pady=12)
    tk.Label(root,text="Local scan only • No extraction • Never delete originals based on this report").pack()
    log=tk.Text(root,width=82,height=20,wrap='word')
    log.pack(padx=16,pady=12)
    q=queue.Queue()
    def poll():
        for _ in range(100):
            try: line=q.get_nowait()
            except queue.Empty: break
            if line is None:
                button.config(state='normal')
                return
            log.insert('end',line+'\n')
            log.see('end')
        root.after(100,poll)
    def start():
        folder=filedialog.askdirectory(title="Folder with downloaded ZIPs")
        if not folder: return
        n=simpledialog.askinteger("Expected ZIP count","Count shown by Google (0 if unknown)",minvalue=0,maxvalue=100000)
        if n is None: return
        button.config(state='disabled')
        log.delete('1.0','end')
        def run():
            try: check(folder,n or None,q.put)
            except Exception as e: q.put("Scan failed: "+type(e).__name__)
            finally: q.put(None)
        threading.Thread(target=run,daemon=True).start()
        poll()
    button=tk.Button(root,text="Choose folder…",command=start)
    button.pack(pady=12)
    root.mainloop()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?')
    parser.add_argument('--expected',type=int)
    args=parser.parse_args()
    if args.folder is None:
        try: gui()
        except Exception: parser.error("GUI unavailable. Pass a folder and --expected COUNT.")
    else:
        try: sys.exit(check(args.folder,args.expected))
        except (OSError,ValueError) as e: parser.error(str(e))
