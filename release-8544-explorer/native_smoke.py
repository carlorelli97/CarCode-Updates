"""Check that the Windows system actually opens both Explorer dialogs."""
import ctypes
from ctypes import wintypes as W
import os
import tempfile
import threading
import time
import tkinter as tk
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

root=tk.Tk();root.title('CarCode PDF Windows check');root.geometry('420x180+40+40');root.update()
try:
    with tempfile.TemporaryDirectory() as d:
        check_dialog(root,'Aggiungi PDF',lambda:filedialog.askopenfilenames(parent=root,title='Aggiungi PDF',initialdir=d,filetypes=[('Documenti PDF','*.pdf')]))
        check_dialog(root,'Salva PDF Standard',lambda:filedialog.asksaveasfilename(parent=root,title='Salva PDF Standard',initialdir=d,initialfile='File di stampa.pdf',defaultextension='.pdf',filetypes=[('PDF','*.pdf')],confirmoverwrite=False))
finally:
    root.destroy()
