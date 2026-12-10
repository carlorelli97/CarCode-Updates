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
 original_info=dialoghi.dialogs.showinfo
 dialoghi.dialogs.showinfo=lambda title,*args,**kw: None if title=='Modalità protetta' else original_info(title,*args,**kw)
 group=a._nav_buttons['Dispositivi ▾'];group.invoke();a.update_idletasks()
 last=a._nav_buttons['Connessione']
 # These are the exact four siblings, not separate settings menu items.
 assert [text(w) for w in last.master.winfo_children()]==['Palmari','Pack','Impostazioni dispositivi','Connessione']
 assert 'Pack ed etichette' not in a._nav_buttons and all(a._nav_buttons[k].winfo_viewable() for k in ('Palmari','Pack','Impostazioni dispositivi','Connessione'))
 a._nav_buttons['Palmari'].invoke()
 scanner=a._scanner_window
 assert scanner is a._embedded_active and scanner.menu=='Palmari'
 a._nav_buttons['Connessione'].invoke()
 assert scanner is a._embedded_active and scanner.menu=='Connessione'
 a._nav_buttons['Palmari'].invoke()
 assert scanner is a._embedded_active and scanner.menu=='Palmari'
 a._nav_buttons['Pack'].invoke();a.update_idletasks()
 pack=a._pack_page
 assert a._embedded_active is pack and pack.menu=='Pack'
 assert find(pack,'Licenza aziendale non verificata. La coda non può partire.').winfo_viewable()
 assert not any(isinstance(w,tk.Toplevel) for w in descendants(a))
 find(pack,'Impostazioni dispositivi').invoke();a.update_idletasks()
 page=a._device_settings_page
 assert a._embedded_active is page and page.menu=='Impostazioni dispositivi'
 assert find(page,'Palmari').winfo_viewable() and find(page,'Pack').winfo_viewable()
 assert find(page,'Archivio ordini non configurato per i palmari.').winfo_viewable()
 find(page,'Ordini palmari').invoke();assert a._embedded_active is scanner and scanner.menu=='Palmari'
 a._nav_buttons['Impostazioni dispositivi'].invoke()
 find(page,'Impostazioni connessione').invoke();assert a._embedded_active is scanner and scanner.menu=='Connessione'
 # Controlled authorization: do not contact a server or real printer.
 # Use a fake explicit Scanner archive; it is passed only as a binding hint, never exposed in UI.
 os.environ.pop('CARCODE_COLLAUDO_ISOLATO')
 a._safe_mode=False
 archive='https://script.google.com/macros/s/FAKE_SCANNER_ARCHIVE/exec'
 ready=threading.Event()
 seen=[]
 def fake_pair(where,name):
  seen.append((where,name));ready.set();return '987654'
 with patch.object(pack_pagina,'verified_company',return_value=SimpleNamespace(client_id='FAKE_LICENSE')), \
      patch.object(pack_pagina.logic,'load',return_value={}), \
      patch.object(pack_pagina.logic,'find_sumatra',return_value=''), \
      patch.object(palmari,'active_config',return_value={'url':archive}), \
      patch.object(pack_abbinamento,'genera_codice',side_effect=fake_pair):
  a._nav_buttons['Impostazioni dispositivi'].invoke();a.update_idletasks()
  page=a._device_settings_page
  assert find(page,'Archivio ordini configurato per i palmari.').winfo_viewable()
  assert not any('FAKE_SCANNER_ARCHIVE' in text(w) for w in descendants(page))
  find(page,'Genera codice Pack').invoke()
  assert ready.wait(2)
  end=time.monotonic()+2
  while time.monotonic()<end:
   a.update()
   if any('Codice Pack: 987654' in text(w) for w in descendants(page)):break
   time.sleep(.025)
  else:raise AssertionError('absent fake OTP result')
  assert seen==[(archive,'Pack')]
  a._nav_buttons['Pack'].invoke();a.update_idletasks()
  pack=a._pack_page
  assert a._embedded_active is pack and find(pack,'Coda etichette').winfo_viewable()
  assert find(pack,'Avvia coda').cget('state')=='disabled'
  assert a._pack_queue.busy() is False
  assert not any(isinstance(w,tk.Toplevel) for w in descendants(a))
 a._closing_app=True
 for entry in a.tk.splitlist(a.tk.call('after','info')):a.tk.call('after','cancel',entry)
 a.destroy();dialoghi.dialogs.showinfo=original_info
 print('PASS: real Tk 950x545, four exact device items, both settings sections, original Scanner/Connexion, controlled OTP tied to configured warehouse, disabled unconfigured print queue, single Windows application.')
if __name__=='__main__':test()
