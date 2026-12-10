"""Check that the Windows system actually opens both Explorer dialogs."""
import ctypes
from ctypes import wintypes as W
import os
import tempfile
import threading
import time
import tkinter as tk
import runpy,sys
from pathlib import Path
from tkinter import filedialog

user=ctypes.WinDLL('user32',use_last_error=True)
HWND=W.HWND
CALLBACK=ctypes.WINFUNCTYPE(W.BOOL, HWND, W.LPARAM)
user.EnumWindows.argtypes=(CALLBACK,W.LPARAM)
user.EnumWindows.restype=W.BOOL
user.GetWindowThreadProcessId.argtypes=(HWND,ctypes.POINTER(W.DWORD))
user.GetWindowTextW.argtypes=(HWND,W.LPWSTR,ctypes.c_int)
user.GetClassNameW.argtypes=(HWND,W.LPWSTR,ctypes.c_int)
user.IsWindowVisible.argtypes=(HWND,)
user.PostMessageW.argtypes=(HWND,W.UINT,W.WPARAM,W.LPARAM)

def check_dialog(root,title,invoke):
    seen=[]
    @CALLBACK
    def scan(h,_):
        p=W.DWORD()
        user.GetWindowThreadProcessId(h,ctypes.byref(p))
        if p.value==os.getpid() and user.IsWindowVisible(h):
            name=ctypes.create_unicode_buffer(256)
            kind=ctypes.create_unicode_buffer(64)
            user.GetWindowTextW(h,name,len(name))
            user.GetClassNameW(h,kind,len(kind))
            if name.value==title and kind.value=='#32770':
                seen.append(name.value)
                user.PostMessageW(h,0x10,0,0) # close, equivalent to cancelling this synthetic dialog
                return False
        return True
    def close():
        until=time.monotonic()+15
        while time.monotonic()<until:
            user.EnumWindows(scan,0)
            if seen:return
            time.sleep(.15)
        print('Native Windows dialog did not appear:',title,flush=True)
        os._exit(22)
    t=threading.Thread(target=close,daemon=True);t.start()
    result=invoke()
    t.join(16)
    assert seen==[title] and not result, (title,seen,result)
    print('PASS: finestra Esplora file di Windows visibile e annullabile:',title)

# Execute the actual installation's code and trigger App controls, not tkinter alone.
install=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as isolated:
    sandbox=Path(isolated)
    os.environ.update(APPDATA=str(sandbox/'appdata'),LOCALAPPDATA=str(sandbox/'local'),
                      CARCODE_COLLAUDO_ISOLATO='1',CARCODE_MODALITA_SICURA='1')
    sys.path.insert(0,str(install))
    mod=runpy.run_path(str(install/'CarCode.pyw'),run_name='verify_native_pdf_app')
    mod['App']._offri_google_prima_attivazione=lambda self:None
    mod['App']._recupera_lavoro=lambda self:None
    from carcode_modules import dialoghi
    original=dialoghi.dialogs.showinfo
    dialoghi.dialogs.showinfo=lambda title,*a,**k:None if title=='Modalità protetta' else original(title,*a,**k)
    app=mod['App']()
    app.state('normal')
    app.geometry('960x625+40+40')
    app._dashboard_page('pdf')
    app.update()
    def all_widgets(widget):
        for child in widget.winfo_children():
            yield child
            yield from all_widgets(child)
    def caption(widget):
        try:return str(widget.cget('text'))
        except (AttributeError,tk.TclError,ValueError):return ''
    add=next(w for w in all_widgets(app) if caption(w)=='+  Aggiungi PDF')
    assert add.winfo_viewable()
    try:
        # Without monkeypatching any picker, deliberately sabotage the stable
        # wrapper surface which old tests used to check without pressing the app.
        from tkinter import filedialog as shell
        def wrong(**options):raise AssertionError('The UI called the old wrapper')
        shell.askopenfilenames=wrong
        shell.asksaveasfilename=wrong
        check_dialog(app,'Aggiungi PDF',add.invoke)
        app._sorgenti_elaborazione=[]
        check_dialog(app,'Salva PDF Standard',lambda:app._chiedi_nomi_pdf({'normali':1,'prime':0}))
        check_dialog(app,'Salva PDF Prime',lambda:app._chiedi_nomi_pdf({'normali':0,'prime':1}))
    finally:
        app._closing_app=True
        for timer in app.tk.splitlist(app.tk.call('after','info')):app.tk.call('after','cancel',timer)
        app.destroy()
