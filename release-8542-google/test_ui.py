import os,runpy,tempfile,sys,zipfile
from pathlib import Path
testroot=tempfile.TemporaryDirectory()
src=Path(testroot.name)
with zipfile.ZipFile(Path(__file__).parent/'release/CarCode-update.zip') as archive:archive.extractall(src)
(src/'carcode_version.json').write_text('{"version":"8.5.42"}')
sys.path.insert(0,str(src))
import tkinter as tk
from carcode_modules.dialoghi import dialogs,filedialog,chosen_path,matches
def descendants(w):
 for x in w.winfo_children():
  yield x
  yield from descendants(x)
def text(w):
 try:return str(w.cget('text'))
 except (tk.TclError,AttributeError,ValueError):return ''
def find(g,label):
 return next(x for x in descendants(g) if text(x)==label)
def verify_settings(room):
 m=runpy.run_path(str(src/'CarCode.pyw'),run_name='smoke')
 a=m['App']()
 a.state('normal');a.geometry('950x545+0+0');a.update_idletasks()
 find(a,'☰  Chiudi menu')
 counts=[find(a,label) for label in ('ORDINI DISTINTI','PAGINE PRIME','PAGINE STANDARD','DOPPI • PAGINE','ORDINI ESTERI')]
 assert len({c.master.winfo_rooty() for c in counts})==1 and len({c.master.master for c in counts})==1
 li=find(a,'Sincronizza zone')
 parents=li.master
 expected=['Sincronizza zone','Diagnostica','Aggiorna ora','Versione installata: ']
 actual=[text(x) for x in parents.winfo_children()]
 assert all(x.startswith(y) for x,y in zip(actual,expected)),actual
 coords=[(x.winfo_rootx(),x.winfo_rooty(),x.winfo_height()) for x in parents.winfo_children()[:4]]
 assert [p[0] for p in coords]==sorted(p[0] for p in coords) and max(y for _,y,_ in coords)-min(y for _,y,_ in coords)<=3,coords
 assert find(a,'Versione installata: '+a._versione_installata).winfo_rootx()+find(a,'Versione installata: '+a._versione_installata).winfo_width()<=a.winfo_rootx()+a.winfo_width()
 setting=a._nav_buttons['Impostazioni ▾'];setting.invoke();a.update_idletasks()
 child=a._nav_buttons['Impostazioni PDF'];assert child.winfo_ismapped()
 assert child.winfo_rooty()<a.winfo_rooty()+a.winfo_height()-25
 find(a,'☰  Chiudi menu').invoke();a.update_idletasks();assert text(setting)==''
 setting.invoke();a.update_idletasks();assert child.winfo_ismapped() and text(setting)=='Impostazioni ▾'
 a.mostra_stato_aggiornamento('CarCode è aggiornato.')
 assert a._update_status.get()=='CarCode è aggiornato.' and a._update_status_label.winfo_manager()
 # Badge always opens the CarCode account settings, not an external window.
 a._stato_google_badge.invoke();a.update_idletasks()
 page=a._access_backup_page
 assert page.winfo_ismapped() and find(page,'Account Google e backup').winfo_viewable()
 assert find(page,'Collega Google').winfo_viewable()
 assert not find(page,'Disconnetti da questo PC').winfo_viewable()
 advanced=find(page,'Mostra opzioni');advanced.invoke();a.update_idletasks()
 assert find(page,'Disconnetti da questo PC').winfo_ismapped() and text(advanced)=='Nascondi opzioni'
 advanced.invoke();a.update_idletasks()
 assert not find(page,'Disconnetti da questo PC').winfo_viewable()
 # Use a fake profile only; never call Google or use a saved user token.
 import io
 from PIL import Image
 from carcode_modules.google_profile import GoogleProfile
 simulated=io.BytesIO();Image.new('RGB',(16,16),(50,100,150)).save(simulated,format='PNG')
 a._google_profile=GoogleProfile('Carlo di esempio',simulated.getvalue())
 a._google_profile_requested=True
 token=Path(m['SKU_TOKEN'])
 token.parent.mkdir(parents=True,exist_ok=True);token.write_text('{}')
 a._aggiorna_badge_google(True)
 assert 'Carlo di esempio' in text(a._stato_google_badge)
 assert a._stato_google_badge.cget('image') is a._google_profile_image
 token.unlink()
 a._dimentica_profilo_google();a._aggiorna_badge_google()
 assert 'Carlo' not in text(a._stato_google_badge)
 print('PASS: schermata Google semplificata, opzioni chiuse, nome e foto del profilo simulato, reset sicuro.')
 # The association takes no modal grab; the dashboard is still accessible.
 a.apri_scanner();a.update_idletasks()
 palmari=a._scanner_window
 assert palmari is a._embedded_active
 find(palmari,'GENERA OTP').invoke();a.update_idletasks()
 assert find(palmari,'Associa un palmare').winfo_viewable()
 assert a.grab_current() is None
 a._dashboard_page('dashboard');a.update_idletasks()
 assert a._dashboard.winfo_viewable()
 print('PASS: associazione del palmare dentro CarCode; nessuna finestra blocca la navigazione.')
 a._closing_app=True
 for task in a.tk.splitlist(a.tk.call('after','info')):a.tk.call('after','cancel',task)
 a.destroy()
 print('PASS: schermata reale 950×545, comandi allineati, versione leggibile, menu scorrevole e stato aggiornamento interno.')
def verify_dialogs(room):
 r=tk.Tk();r.geometry('950x545');r.update_idletasks()
 error=[]
 def action(check):
  try:
   win=next(w for w in r.winfo_children() if isinstance(w,tk.Toplevel))
   assert win.overrideredirect()
   check(win)
  except Exception as exc:
   error.append(exc);print(type(exc).__name__,repr(exc),flush=True)
   for w in r.winfo_children():
    if isinstance(w,tk.Toplevel):w.destroy()
 def answer_no(w):
  assert text(w.focus_get())=='No',text(w.focus_get())
  find(w,'No').invoke()
 r.after(100,lambda:action(answer_no))
 assert dialogs.askyesno('Conferma addebito','Non addebita nulla',parent=r,default='no') is False
 room=room/'documents';room.mkdir()
 (room/'A.pdf').touch();(room/'B.pdf').touch();(room/'altro.csv').touch()
 def choose(w):
  ls=next(x for x in descendants(w) if isinstance(x,tk.Listbox))
  assert len(ls.get(0,'end'))==2,ls.get(0,'end')
  ls.selection_set(0,1);find(w,'Apri').invoke()
 r.after(100,lambda:action(choose))
 assert filedialog.askopenfilenames(parent=r,initialdir=room,filetypes=[('PDF','*.pdf')])==tuple(str(room/x) for x in ('A.pdf','B.pdf'))
 r.after(100,lambda:action(lambda w:find(w,'Annulla').invoke()))
 assert filedialog.askdirectory(parent=r,initialdir=room)==''
 r.after(100,lambda:action(lambda w:find(w,'Salva').invoke()))
 assert filedialog.asksaveasfilename(parent=r,initialdir=room,initialfile='Esito',defaultextension='.csv')==str(room/'Esito.csv')
 # An offline Desktop or network share cannot freeze the dialog.
 import time
 from unittest.mock import patch
 from carcode_modules import dialoghi
 scan=dialoghi.os.scandir
 def slow(path):
  if Path(path)==room:time.sleep(.65)
  return scan(path)
 r.after(100,lambda:action(lambda w:find(w,'Annulla').invoke()))
 start=time.monotonic()
 with patch.object(dialoghi.os,'scandir',slow):
  assert filedialog.asksaveasfilename(parent=r,initialdir=room,initialfile='Esito')==''
 assert time.monotonic()-start<.55,'Annulla was blocked by the file scan'
 (room/'Gia.pdf').touch()
 r.after(150,lambda:action(lambda w:find(w,'Salva').invoke()))
 def check_no_overwrite(w):
  assert not any(isinstance(c,tk.Toplevel) for c in w.winfo_children())
  assert any(getattr(x,'get',lambda:None)()=='Gia.pdf' for x in descendants(w) if isinstance(x,tk.Entry))
  find(w,'Annulla').invoke()
 r.after(350,lambda:action(check_no_overwrite))
 assert filedialog.asksaveasfilename(parent=r,initialdir=room,initialfile='Gia.pdf',confirmoverwrite=False)==''
 print('PASS: lettura lenta non blocca Annulla; nessuna sovrascrittura quando vietata.')
 r.destroy()
 if error:raise error[0]
 assert matches('MOD.XLSX',('*.xlsx','*.csv')) and not matches('X.exe',('*.pdf',))
 print('PASS: conferma No di default, selezione multipla, filtro, estensione e annullamento senza finestre native.')
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 os.environ['APPDATA']=str(d/'appdata');os.environ['LOCALAPPDATA']=str(d/'local')
 os.environ['CARCODE_COLLAUDO_ISOLATO']='1';os.environ['CARCODE_MODALITA_SICURA']='1'
 verify_settings(d)
 verify_dialogs(d)
