import os,runpy,tempfile,sys,shutil,re
from pathlib import Path
from unittest.mock import patch
suite=Path(__file__).parent
tmp=tempfile.TemporaryDirectory()
root=Path(tmp.name)
src=root/'code'
shutil.copytree(suite/'src',src,ignore=shutil.ignore_patterns('__pycache__'))
# Production bundles contain hashed copies; regenerate them for this isolated source test.
import ast,base64,zlib
up=src/'carcode_update.py'
raw=up.read_text()
a=raw.index('# __BUNDLED_START__\n')+len('# __BUNDLED_START__\n');b=raw.index('# __BUNDLED_END__')
module_list=ast.literal_eval(ast.parse(raw[a:b]).body[0].value)
bundled={n:base64.b64encode(zlib.compress((src/n).read_bytes(),9)).decode('ascii') for n in module_list}
up.write_text(raw[:a]+'_BUNDLED_COMPONENTS = '+repr(bundled)+'\n'+raw[b:])
(src/'carcode_version.json').write_text('{"version":"8.5.43"}')
os.environ.update(APPDATA=str(root/'appdata'),LOCALAPPDATA=str(root/'local'),
                  CARCODE_COLLAUDO_ISOLATO='1',CARCODE_MODALITA_SICURA='1')
sys.path.insert(0,str(src))
import tkinter as tk
from carcode_modules import dialoghi
import fitz
def descendants(w):
 for x in w.winfo_children():
  yield x
  yield from descendants(x)
def text(w):
 try:return str(w.cget('text'))
 except (tk.TclError,AttributeError,ValueError):return ''
def find(g,label):
 return next(x for x in descendants(g) if text(x)==label)
def top(app):
 return next(x for x in descendants(app) if isinstance(x,tk.Toplevel))
def test():
 m=runpy.run_path(str(src/'CarCode.pyw'),run_name='smoke')
 m['App']._offri_google_prima_attivazione=lambda self:None
 m['App']._recupera_lavoro=lambda self:None
 a=m['App']()
 original_info=dialoghi.dialogs.showinfo
 dialoghi.dialogs.showinfo=lambda title,*args,**kw: None if title=='Modalità protetta' else original_info(title,*args,**kw)
 def callback_error(exc, value, tb):
  import traceback
  traceback.print_exception(exc,value,tb)
  for w in descendants(a):
   if isinstance(w,tk.Toplevel):w.destroy();break
 a.report_callback_exception=callback_error
 a.state('normal');a.geometry('950x545+0+0');a.update_idletasks()
 a.apri_editor_serie();a.update_idletasks()
 ed=a._editor_serie
 slots=m['NOMI_SERIE']; names=[ed.pulsanti_serie[n] for n,_,_ in slots]
 assert [text(w) for w in names]==[f'Deposito {i}' for i in range(1,5)]
 assert not any('✎' in text(w) for w in descendants(ed))
 assert all(w.winfo_viewable() for w in names)
 rename=find(ed,'Rinomina deposito')
 assert rename.winfo_viewable()
 assert rename.winfo_rootx()+rename.winfo_width()<=a.winfo_rootx()+a.winfo_width()
 old_config=ed._config()
 def fill():
  w=top(a);assert w.overrideredirect()
  e=next(x for x in descendants(w) if isinstance(x,tk.Entry));assert e.get()=='Deposito 2'
  e.delete(0,'end');e.insert(0,'Enzo');find(w,'Conferma').invoke()
 names[1].invoke()
 a.after(150,fill);rename.invoke()
 assert text(names[1])=='Enzo'
 assert ed._config()['nomi_luoghi']=={str(slots[1][1]):'Enzo'}
 assert ed._config()['serie']==old_config['serie']
 cfg=ed._config()
 cfg['serie'][slots[1][0]]['articoli']='Maglia demo'
 assert m['analizza_config'](cfg)[0]['nomi']==[n for n,_,_ in slots]
 assert m['prova_titolo'](cfg,'Maglia demo taglia 2').startswith('Enzo:')
 ed.pulsanti_serie['gruppi'].invoke();assert rename.cget('state')=='disabled'
 ed.chiudi();a._dashboard_page('pdf');a.update_idletasks()
 downloads=root/'Downloads'; downloads.mkdir()
 docs=root/'Documents'; docs.mkdir(); desktop=root/'Desktop'; desktop.mkdir()
 for directory,name in [(downloads,'Ordini A.pdf'),(downloads,'Ordini B.PDF'),(docs,'Ordini C.pdf'),(downloads,'.segreto.pdf')]:
  with fitz.open() as pdf:
   pdf.new_page();pdf.save(directory/name)
 (downloads/'.cache').mkdir(); (downloads/'AppData').mkdir();(downloads/'Altro.csv').touch()
 (downloads/'Sotto').mkdir()
 errors=[]
 def step(cb):
  def perform():
   try:cb(top(a))
   except Exception as exc:
    errors.append(exc)
    top(a).destroy()
  a.after(180,perform)
 def first(w):
  assert w.overrideredirect()
  ls=next(x for x in descendants(w) if isinstance(x,tk.Listbox))
  assert len(ls.get(0,'end'))==3,ls.get(0,'end')
  assert any(x.strip()=='Ordini B.PDF' for x in ls.get(0,'end'))
  assert str(find(w,'Aggiungi selezionati').cget('state'))=='disabled'
  assert find(w,'Desktop').winfo_viewable()
  find(w,'Seleziona tutti i PDF').invoke()
  find(w,'Aggiungi 2 PDF').invoke()
 def second(w):
  find(w,'Documenti').invoke()
  step(choose_document)
 def choose_document(w):
  ls=next(x for x in descendants(w) if isinstance(x,tk.Listbox))
  assert ls.get(0).strip()=='Ordini C.pdf'
  find(w,'Seleziona tutti i PDF').invoke();find(w,'Aggiungi 1 PDF').invoke()
 def again(w):
  ls=next(x for x in descendants(w) if isinstance(x,tk.Listbox))
  assert ls.get(0).strip()=='Ordini C.pdf'
  find(w,'Annulla').invoke()
 with patch.object(dialoghi,'cartelle_pdf',return_value=(downloads,docs,desktop)):
  picker=find(a,'+  Aggiungi PDF')
  step(first);picker.invoke()
  if errors:raise errors[0]
  assert tuple(Path(f).name for f in a.file_pdf)==('Ordini A.pdf','Ordini B.PDF')
  step(second);picker.invoke()
  if errors:raise errors[0]
  assert len(a.file_pdf)==3
  step(again);picker.invoke()
  if errors:raise errors[0]
  assert len(a.file_pdf)==3
 a._closing_app=True
 for entry in a.tk.splitlist(a.tk.call('after','info')):a.tk.call('after','cancel',entry)
 a.destroy()
 dialoghi.dialogs.showinfo=original_info
 print('PASS: schermata reale Tk 950x545; nomi senza codici, rinomina effettiva non altera routing; picker CarCode, filtro e multiselezione, scorciatoie, memoria, annullamento.')
def generic_dialog_regressions():
 # Reuse the official baseline suite for other callers of the shared file picker.
 core=(suite.parent/'release-8542-google'/'test_ui.py').read_text(encoding='utf-8')
 case=core[core.index('def verify_dialogs('):core.index('with tempfile.TemporaryDirectory() as d:')]
 ns={**globals(), 'dialogs':dialoghi.dialogs,'filedialog':dialoghi.filedialog,
     'matches':dialoghi.matches,'chosen_path':dialoghi.chosen_path}
 exec(case,ns)
 with tempfile.TemporaryDirectory() as isolated:
  ns['verify_dialogs'](Path(isolated))
if __name__=='__main__':
 test()
 generic_dialog_regressions()
