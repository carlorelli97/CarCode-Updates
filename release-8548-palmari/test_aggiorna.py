import os,runpy,tempfile,sys,shutil,re
from pathlib import Path
from unittest.mock import patch
suite=Path(__file__).parent
tmp=tempfile.TemporaryDirectory()
root=Path(tmp.name)
src=Path(sys.argv[1]).resolve(); assert (src/'CarCode.pyw').is_file()
os.environ.update(APPDATA=str(root/'appdata'),LOCALAPPDATA=str(root/'local'),
                  CARCODE_COLLAUDO_ISOLATO='1',CARCODE_MODALITA_SICURA='1')
sys.path.insert(0,str(src))
import tkinter as tk
from carcode_modules import dialoghi
from types import SimpleNamespace
import time,threading
def descendants(w):
 for x in w.winfo_children():
  yield x
  yield from descendants(x)
def text(w):
 try:return str(w.cget('text'))
 except (tk.TclError,AttributeError,ValueError):return ''
def find(g,label):
 return next(x for x in descendants(g) if text(x)==label)
def test():
 m=runpy.run_path(str(src/'CarCode.pyw'),run_name='smoke')
 from carcode_modules import palmari,pack_pagina,pack_abbinamento
 m['App']._offri_google_prima_attivazione=lambda self:None
 m['App']._recupera_lavoro=lambda self:None
 a=m['App']()
 a.state('normal');a.geometry('950x545+0+0');a.update_idletasks()
 def cb_error(exc,value,tb):raise value.with_traceback(tb)
 a.report_callback_exception=cb_error
 updater_clicks=[]
 import customtkinter as ctk
 def footer_buttons(label):
  return [w for w in descendants(a._footer) if isinstance(w,ctk.CTkButton) and text(w)==label]
 with patch('carcode_update.check',side_effect=lambda app,manual=False:updater_clicks.append(manual)):
  a.mostra_avviso_aggiornamento('8.5.47',lambda:None)
  a.mostra_avviso_aggiornamento('8.5.48',lambda:None)
  buttons=footer_buttons('Aggiorna ora')
  assert len(buttons)==1
  assert len(footer_buttons('Ricordamelo domani'))==1
  assert not any('Disponibile 8.5.47'==text(w) for w in descendants(a._footer))
  assert find(a._footer,'Disponibile 8.5.48')
  buttons[0].cget('command')();assert updater_clicks==[True]
  footer_buttons('Ricordamelo domani')[0].invoke()
  assert a._update_notice is None
  assert len(footer_buttons('Aggiorna ora'))==1
 print('PASS: un solo Aggiorna ora, avvisi non duplicati, click manuale e rinvio')
 a._closing_app=True
 for entry in a.tk.splitlist(a.tk.call('after','info')):a.tk.call('after','cancel',entry)
 a.destroy()
if __name__=='__main__':test()
