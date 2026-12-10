from pathlib import Path
from unittest.mock import patch
from threading import Event
from tempfile import TemporaryDirectory
import sys, ast, types, queue
src=Path(sys.argv[1]).resolve();sys.path.insert(0,str(src))
from carcode_modules import palmari, manutenzione, storico
cfg={'url':'TEST','token':'FAKE','device':'FAKE'}
data={str(i):{'lines':[{'sku':'A','qty':1}]} for i in range(203)}
seen=[]
def run(stop_before=False, during_first=False, during_last=False):
 stop=Event()
 if stop_before:stop.set()
 seen.clear()
 def req(*args,**kw):
  assert args[3]=='import'
  seen.append(tuple(kw['orders']))
  if during_first or (during_last and len(seen)==3):stop.set()
  return {'orders':kw['orders']}
 with patch.object(palmari,'prepara_lotto',return_value=(data,{})),patch.object(palmari,'request',side_effect=req),patch.object(storico,'arricchisci_invio'),patch.object(storico,'aggiorna_meta_many'),patch.object(storico,'listing_key',return_value=None):
  try:return palmari.invia_lotto_auto([],{},None,None,{},None,cfg,lambda _:None,stop=stop)
  except palmari.InvioInterrotto as e:return e
assert run(stop_before=True).started is False and not seen
assert run(during_first=True).started is True and [len(b) for b in seen]==[100]
assert run(during_last=True).started is True and [len(b) for b in seen]==[100,100,3]
assert run()[1]==203 and [len(b) for b in seen]==[100,100,3]
with TemporaryDirectory() as d:
 box=manutenzione.Outbox(d)
 pending=box.add([],{},None,''); inflight=box.add([],{},None,''); box.state(inflight,'sending')
 assert box.stop_pending()==1
 assert not manutenzione.Outbox(d).pending()
 assert '"stopped"' in (box.folder/(pending['id']+'.json')).read_text()
 assert box.count_review()==1
# Verify close prompt semantics through the real entry method without opening a network connection.
raw=ast.parse((src/'CarCode.pyw').read_text());klass=next(k for k in raw.body if isinstance(k,ast.ClassDef) and k.name=='App')
entry=next(k for k in klass.body if isinstance(k,ast.FunctionDef) and k.name=='_chiudi_sicuro')
calls=[]; messages=types.SimpleNamespace(askyesno=lambda *a,**kw:False)
ns={'messagebox':messages}
exec(compile(ast.Module(body=[entry],type_ignores=[]),'test','exec'),ns)
q=queue.Queue();q.put(object())
app=types.SimpleNamespace(_flush_pagina=lambda:None,_in_elaborazione=False,_auto_send_queue=q,_close_after_auto_send=False,_interrompi_invio_chiudi=lambda:calls.append('stop'))
ns['_chiudi_sicuro'](app);assert calls==[]
messages.askyesno=lambda *a,**kw:True
ns['_chiudi_sicuro'](app);assert calls==['stop']
print('PASS: annulla prima del primo invio o fra gruppi, conserva coda fermata dopo riavvio, esito ambiguo da verificare, conferma di chiusura')
