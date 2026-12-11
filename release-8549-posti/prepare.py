import ast,base64,hashlib,io,json,zipfile,zlib,urllib.request,tempfile,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
prior=here.parent/'release-8548-palmari'
digest=lambda b:hashlib.sha256(b).hexdigest()
url='https://github.com/carlorelli97/CarCode-Updates/releases/download/v8.5.48/'
def baseline(name,expected,folder):
    p=folder/name
    urllib.request.urlretrieve(url+name,p)
    assert digest(p.read_bytes())==expected,name
    return p
def replace_once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
METHODS=r'''
    def request_places(self):
        if not self.allowed():return
        if self.places_panel.winfo_manager():
            self.places_panel.pack_forget();return
        self.places_panel.pack(fill='x',pady=(4,8),after=self.controls)
        self.places_entry.focus_set()

    def places_message(self,send=False):
        if not self.allowed():return
        try:
            current=licenses.verified_company()
            if not current or current.client_id!=self.company:
                raise ValueError('Licenza aziendale non verificata.')
            count=self.places_entry.get().strip()
            subject,body=make_places_request(current.client_id,count,
                self.places_usage if self.fresh else None)
        except (ValueError,TypeError) as exc:
            self.places_note.configure(text=str(exc));return
        except Exception:
            self.places_note.configure(text='Impossibile verificare la licenza. Riprova.');return
        try:
            self.frame.clipboard_clear();self.frame.clipboard_append(body)
        except Exception:
            self.places_note.configure(text='Impossibile copiare il testo della richiesta.');return
        self.places_note.configure(text='Testo copiato. La richiesta non è ancora inviata.')
        if send:
            import webbrowser
            from urllib.parse import quote,urlencode
            link='mailto:carlo.relli.97@gmail.com?'+urlencode({'subject':subject,'body':body},quote_via=quote)
            try:
                opened=webbrowser.open(link)
            except Exception:
                opened=False
            self.places_note.configure(text=('Conferma l’invio nell’app di posta. Testo copiato.'
                if opened else 'Apri la posta e incolla il testo copiato. Destinatario: carlo.relli.97@gmail.com.'))
'''
HELPER=r'''
def make_places_request(company,count,usage=None):
    if not isinstance(company,str) or not company.strip() or len(company)>200 or any(ord(c)<32 or ord(c)==127 for c in company):
        raise ValueError('Licenza aziendale non valida.')
    if not isinstance(count,str) or not re.fullmatch(r'[0-9]{1,3}',count) or not 1<=int(count)<=999:
        raise ValueError('Inserisci il numero di posti aggiuntivi (da 1 a 999).')
    lines=['Richiesta aumento posti palmari CarCode','',
           'ID licenza aziendale: '+company,'Posti aggiuntivi richiesti: '+str(int(count))]
    if usage is not None:
        used,maximum=usage
        lines+=['Palmari attivi: '+str(used),'Limite attuale: '+str(maximum)]
    lines+=['','Chiedo all’amministratore di valutare l’aumento del limite.']
    return 'CarCode - Richiesta posti palmari aggiuntivi','\r\n'.join(lines)

'''
UI=r'''
        self.places_btn=self.button(self.controls,'Richiedi posti palmari',self.request_places,'#215A9B')
        self.places_btn.pack(side='left',padx=(8,0))
        self.places_usage=None
        self.places_limit=self.label(box,'Posti palmari: verifica il limite con Aggiorna elenco.')
        self.places_limit.pack(fill='x',pady=(0,4))
        self.places_panel=tk.Frame(box,bg='#16263D')
        self.label(self.places_panel,'Richiesta posti aggiuntivi',bold=True).pack(fill='x')
        self.label(self.places_panel,'Quanti palmari vuoi aggiungere alla licenza?').pack(fill='x')
        self.places_entry=tk.Entry(self.places_panel,font=('Segoe UI',12),bg='#263C56',fg='#FFFFFF',insertbackground='#FFFFFF',relief='flat',width=8)
        self.places_entry.insert(0,'1');self.places_entry.pack(anchor='w',ipady=4,pady=(4,6))
        reqbar=tk.Frame(self.places_panel,bg='#16263D');reqbar.pack(fill='x')
        self.button(reqbar,'Prepara richiesta email',lambda:self.places_message(True),'#215A9B').pack(side='left',padx=(0,7))
        self.button(reqbar,'Copia richiesta',lambda:self.places_message(False)).pack(side='left',padx=(0,7))
        self.button(reqbar,'Chiudi richiesta',self.request_places).pack(side='left')
        self.places_note=self.label(self.places_panel,'Il limite cambia solo dopo approvazione dell’amministratore.')
        self.places_note.pack(fill='x',pady=(4,0))
'''
with tempfile.TemporaryDirectory() as work:
    folder=Path(work)
    base=baseline('CarCode-update.zip','6ae6d7d0bce4d5a4e77626dddac6b35fd490d743fa79bdf6eab7ab93e3ae461c',folder)
    full=baseline('CarCode_8.5.48.zip','1bb9a30e05165201b4ad110634e87bbfef27ca650a457e8b9e9306f78cbe416a',folder)
    with zipfile.ZipFile(base) as z:files={n:z.read(n) for n in z.namelist()}
    name='carcode_modules/palmari_dispositivi.py'
    s=files[name].decode('utf-8').replace('\r\n','\n')
    s=replace_once(s,'class DeviceRegistry:',HELPER+'class DeviceRegistry:')
    s=replace_once(s,"        self.add_btn.pack(side='left')","        self.add_btn.pack(side='left')\n"+UI.rstrip())
    s=replace_once(s,'    def issue_otp(self,target,name,complete,failed):',METHODS+'\n    def issue_otp(self,target,name,complete,failed):')
    s=replace_once(s,'for button in (self.refresh_btn,self.add_btn):','for button in (self.refresh_btn,self.add_btn,self.places_btn):')
    s=replace_once(s,"            self.rows=result['dispositivi']","            self.rows=result['dispositivi']\n            self.places_usage=(result['occupati'],result['max'])\n            self.places_limit.configure(text=f\"Posti palmari: {result['occupati']} / {result['max']} · Disponibili: {max(0,result['max']-result['occupati'])}\")")
    files[name]=s.encode('utf-8')
    for n in ('CarCode.pyw','carcode_modules/windows_pc.py'):
        files[n]=files[n].replace(b'8.5.48',b'8.5.49')
    up=files['carcode_update.py'].decode().replace('\r\n','\n')
    a=up.index('# __BUNDLED_START__\n')+len('# __BUNDLED_START__\n')
    b=up.index('# __BUNDLED_END__')
    mods=set(ast.literal_eval(ast.parse(up[a:b]).body[0].value))|{name}
    bundle={n:base64.b64encode(zlib.compress(files[n],9)).decode() for n in sorted(mods)}
    files['carcode_update.py']=(up[:a]+'_BUNDLED_COMPONENTS = '+repr(bundle)+'\n'+up[b:]).encode()
    for n,data in files.items():
        if n.endswith(('.py','.pyw')):compile(data,n,'exec')
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(files.items()):z.writestr(zipfile.ZipInfo(n),data,compress_type=zipfile.ZIP_DEFLATED)
    payload=archive.getvalue()
    meta={'version':'8.5.49','base_version':'8.5.7','cumulative':True,'sha256':digest(payload),'files':{n:digest(data) for n,data in sorted(files.items())}}
    output=here/'release';output.mkdir(exist_ok=True)
    (output/'CarCode-update.zip').write_bytes(payload)
    (output/'version.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    meta_json=(output/'version.json').read_bytes()
    outer=output/'CarCode_8.5.49.zip'
    with zipfile.ZipFile(full) as old,zipfile.ZipFile(outer,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for item in old.infolist():
            n=item.filename
            if n.startswith('__pycache__/') or n.endswith('.pyc'):continue
            data=old.read(n)
            if n in ('patch.zip','CarCode-update.zip'):data=payload
            elif n in ('manifest.json','version.json'):data=meta_json
            elif n=='carcode_update.py':data=files[n]
            elif n=='aggiorna_tutto.py':
                data=data.replace(b'8.5.48',b'8.5.49')
                assert b"'8.5.47','8.5.49'" in data
                data=data.replace(b"'8.5.47','8.5.49'",b"'8.5.47','8.5.48','8.5.49'")
                compile(data,n,'exec')
            elif n.endswith('.bat') or n=='LEGGIMI.txt':data=data.replace(b'8.5.48',b'8.5.49')
            z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.startswith('runtime/') else None)
    with zipfile.ZipFile(outer) as z:
        assert z.testzip() is None and z.read('patch.zip')==payload and z.read('CarCode-update.zip')==payload
# Reuse previous installer and regression tests unchanged apart from version and new tests.
for n in ('test_ui.py','check_native_app_windows.py','test_layout_sku.py','test_aggiorna.py','test_stop.py'):
    shutil.copyfile(prior/n,here/n)
s=(prior/'CarCodeSetup.cs').read_text(encoding='utf-8-sig').replace('8.5.48','8.5.49')
(here/'CarCodeSetup.cs').write_text(s,encoding='utf-8')
s=(prior/'test_dispositivi.py').read_text(encoding='utf-8')
s=replace_once(s,"  assert present(settings,'Secondo palmare') and not present(settings,'Rinomina')",'''  assert present(settings,'Secondo palmare') and not present(settings,'Rinomina')
  assert present(settings,'Posti palmari: 2 / 3 · Disponibili: 1')
  find(settings,'Richiedi posti palmari').invoke();a.update()
  assert find(settings,'Prepara richiesta email').winfo_viewable()
  find(settings,'Copia richiesta').invoke()
  copied=a.clipboard_get()
  assert 'ID licenza aziendale: '+org in copied and 'Posti aggiuntivi richiesti: 1' in copied
  assert 'Limite attuale: 3' in copied and token not in copied and 'NO FORWARD' not in copied
  with patch('webbrowser.open',return_value=True) as launch:
   find(settings,'Prepara richiesta email').invoke()
   from urllib.parse import urlparse,parse_qs
   u=urlparse(launch.call_args.args[0]);params=parse_qs(u.query)
   assert u.scheme=='mailto' and u.path=='carlo.relli.97@gmail.com'
   assert 'Posti aggiuntivi richiesti: 1' in params['body'][0]
   assert 'Conferma l’invio' in find(settings,'Conferma l’invio nell’app di posta. Testo copiato.').cget('text')
  assert [q['azione'] for q in calls]==['scanner_lista']
  find(settings,'Chiudi richiesta').invoke()
  for invalid in ('','0','-1','1.5','1000','abc','1\\n2'):
   try:registry.make_places_request(org,invalid)
   except ValueError:pass
   else:raise AssertionError('invalid slots accepted')
  assert 'Posti aggiuntivi richiesti: 5' in registry.make_places_request(org,'5')[1]
  assert 'Limite attuale' not in registry.make_places_request(org,'5')[1]
  print('PASS: request for additional handheld slots, explicit confirmation, no licence writes or secrets, invalid quantities rejected')
'''.rstrip())
(here/'test_dispositivi.py').write_text(s,encoding='utf-8')
s=(prior/'check.ps1').read_text(encoding='utf-8-sig').replace('8.5.48','8.5.49')
(here/'check.ps1').write_text(s,encoding='utf-8')
print('Prepared 8.5.49: cumulative package, installer and isolated regression suite')
