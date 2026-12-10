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
import time
from types import SimpleNamespace
from unittest.mock import Mock,call
from carcode_modules import licenza_otp as licenses
from carcode_modules import palmari_dispositivi as registry
pc='A'*32
dev1='B'*32
dev2='C'*32
org='COMPANY-FAKE'
token='f'*72
def row(dev,state='ATTIVA',name='Palmare prova'):
 return dict(id=org,dispositivo=dev,stato=state,nome=name,versione='3.0.5',
             online=state=='ATTIVA',ultimoControllo='2026-03-01T10:00:00Z')
def payload(*rows):
 return dict(ok=True,idAzienda='CANONICAL-FAKE',dispositivi=list(rows),max=3,
             occupati=sum(r['stato']=='ATTIVA' for r in rows))
context=SimpleNamespace(client_id=org,device_id=pc,expires_at=None,verified_at=None)
class Store:
 def load(self):return dict(id=org,app='Windows',dispositivo=pc,token=token,ordine_token='NO FORWARD')
def request(backend):
 return patch.multiple(licenses,Store=Store,device_id=lambda:pc,verified_company=lambda:context,api=backend)
def security_tests():
 wire=Mock(side_effect=[payload(row(dev1),row(dev2)),{'ok':True},payload(row(dev1,'REVOCATA'),row(dev2))])
 with request(wire):
  after,msg=registry.revoke_device(dev1,org)
  assert after['dispositivi'][dev1]['stato']=='REVOCATA' and 'Revoca verificata' in msg
  q=dict(id=org,app='Windows',dispositivo=pc,token=token)
  assert wire.call_args_list==[call({**q,'azione':'scanner_lista'}),call({**q,'azione':'scanner_revoca','palmare':dev1}),call({**q,'azione':'scanner_lista'})]
 wire=Mock(return_value=payload(row(dev2)))
 with request(wire):
  result,msg=registry.revoke_device(dev1,org)
  assert dev1 not in result['dispositivi'] and 'Nessuna revoca inviata' in msg
  assert [c.args[0]['azione'] for c in wire.call_args_list]==['scanner_lista']
 wire=Mock(side_effect=[payload(row(dev1)),{'ok':True},licenses.ServiceError('synthetic timeout')])
 with request(wire):
  after,msg=registry.revoke_device(dev1,org)
  assert after is None and 'stato finale non verificato' in msg
  assert [c.args[0]['azione'] for c in wire.call_args_list].count('scanner_revoca')==1
 wire=Mock(side_effect=[payload(row(dev1)),{'ok':True},payload(row(dev1))])
 with request(wire):
  after,msg=registry.revoke_device(dev1,org)
  assert after is None and 'non risulta confermata' in msg
 wire=Mock(return_value=payload({**row(dev1),'id':'UNAUTHORIZED-COMPANY'}))
 with request(wire):
  try:registry.read_devices()
  except licenses.ServiceError:pass
  else:raise AssertionError('cross-company list unexpectedly accepted')
 wire=Mock(return_value=payload(row(dev1),row(dev1)))
 with request(wire):
  try:registry.read_devices()
  except registry.RegistryError:pass
  else:raise AssertionError('ambiguous id unexpectedly accepted')
 print('PASS: authenticated company-scoped read and target, read-writes-read acknowledgement, stale/absent target no write, no automatic revoke retry, rejects wrong company or duplicate ID')
def descendants(w):
 for x in w.winfo_children():
  yield x
  yield from descendants(x)
def text(w):
 try:return str(w.cget('text'))
 except (tk.TclError,AttributeError,ValueError):return ''
def find(g,label):
 return next(x for x in descendants(g) if text(x)==label)
def ui_tests():
 m=runpy.run_path(str(src/'CarCode.pyw'),run_name='smoke')
 m['App']._offri_google_prima_attivazione=lambda self:None
 m['App']._recupera_lavoro=lambda self:None
 a=m['App']()
 def cb_error(exc,value,tb):raise value.with_traceback(tb)
 a.report_callback_exception=cb_error
 a.state('normal');a.geometry('950x545+0+0');a.update_idletasks()
 original_info=dialoghi.dialogs.showinfo
 dialoghi.dialogs.showinfo=lambda title,*args,**kw: None if title=='Modalità protetta' else original_info(title,*args,**kw)
 os.environ.pop('CARCODE_COLLAUDO_ISOLATO')
 a._safe_mode=False
 from carcode_modules import pack_pagina
 calls=[]
 mock_rows={dev1:row(dev1,name='Carlo prova'),dev2:row(dev2,name='Secondo palmare')}
 support=[False]
 def endpoint(q,*args,**kw):
  calls.append(q.copy())
  if q['azione']=='scanner_lista':return dict(payload(*mock_rows.values()),rinomina=support[0])
  if q['azione']=='scanner_revoca':
   assert q['palmare']==dev1
   mock_rows[dev1]=dict(mock_rows[dev1],stato='REVOCATA')
   return {'ok':True}
  if q['azione']=='scanner_rinomina':
   assert q['palmare']==dev1 and support[0]
   mock_rows[dev1]=dict(mock_rows[dev1],nome=q['nome'])
   return {'ok':True,'rinominato':True}
  if q['azione']=='scanner_otp':
   assert q['palmare']==dev2 and q['nome']=='Nome sintetico'
   return {'ok':True,'otp':'123456'}
  raise AssertionError('Unexpected operation '+q['azione'])
 def wait_for(pred):
  end=time.monotonic()+3
  while time.monotonic()<end:
   a.update()
   if pred():return
   time.sleep(.025)
  raise AssertionError('settings update not observed')
 def present(page,label):return any(text(w)==label for w in descendants(page))
 with request(endpoint),patch.object(pack_pagina,'verified_company',return_value=context),patch.object(pack_pagina.logic,'load',return_value={}):
  a._nav_buttons['Dispositivi ▾'].invoke();a.update_idletasks()
  a._nav_buttons['Impostazioni dispositivi'].invoke();a.update_idletasks()
  settings=a._device_settings_page
  assert a._embedded_active is settings
  wait_for(lambda:present(settings,'Carlo prova'))
  assert present(settings,'Secondo palmare') and not present(settings,'Rinomina')
  assert find(settings,'Rimuovi').winfo_viewable()
  find(settings,'Verifica stato').invoke()
  wait_for(lambda:present(settings,'Stato di Carlo prova aggiornato dal servizio licenze. Rinomina non disponibile sul server.'))
  support[0]=True
  find(settings,'Aggiorna elenco').invoke()
  wait_for(lambda:present(settings,'Rinomina'))
  find(settings,'Rinomina').invoke();a.update()
  confirm=find(settings,'Salva nome')
  entry=next(w for w in descendants(settings) if isinstance(w,tk.Entry) and w.get()=='Carlo prova')
  entry.delete(0,'end');entry.insert(0,'Nome aggiornato');confirm.invoke()
  wait_for(lambda:present(settings,'Nome aggiornato'))
  assert [q['azione'] for q in calls[-3:]]==['scanner_lista','scanner_rinomina','scanner_lista']
  find(settings,'Rimuovi').invoke()
  find(settings,'Annulla').invoke()
  assert not present(settings,'Conferma rimozione')
  find(settings,'Rimuovi').invoke()
  find(settings,'Conferma rimozione').invoke()
  wait_for(lambda:present(settings,'Revoca verificata. Il palmare non è più autorizzato.'))
  assert sum(text(w)=='Rimuovi' for w in descendants(settings))==1
  assert [q['azione'] for q in calls[-3:]]==['scanner_lista','scanner_revoca','scanner_lista']
  find(settings,'Associa nuovo palmare').invoke();a.update()
  association=find(settings,'Associa un palmare').master
  entries=[w for w in descendants(association) if isinstance(w,tk.Entry)]
  entries[0].insert(0,dev2);entries[1].insert(0,'Nome sintetico')
  find(association,'Genera codice').invoke()
  wait_for(lambda:present(settings,'Codice di associazione creato.'))
  assert a.grab_current() is None
  find(settings,'Ordini palmari').invoke();a.update()
  work=a._embedded_active
  for old in ('GENERA OTP','SINCRONIZZA / STATO','PALMARI AZIENDALI','Genera codice'):assert not present(work,old),old
  assert present(work,'INVIA ORDINI') and present(work,'CERCA ORDINE')
  a._nav_buttons['Pack'].invoke();a.update_idletasks()
  assert a._embedded_active is a._pack_page
  assert not a._pack_queue.busy()
 a._closing_app=True
 for entry in a.tk.splitlist(a.tk.call('after','info')):a.tk.call('after','cancel',entry)
 a.destroy();dialoghi.dialogs.showinfo=original_info
 print('PASS: Tk at 950x545: device cards, guarded rename, fresh status, verified revoke, OTP moved, work actions intact, Pack unaffected')
if __name__=='__main__':security_tests();ui_tests()
