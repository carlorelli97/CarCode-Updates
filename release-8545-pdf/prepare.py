from pathlib import Path
import ast,base64,hashlib,io,json,zipfile,zlib,subprocess,urllib.request,shutil
here=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def baseline(name,digest):
  path=here/name
  if not path.exists():urllib.request.urlretrieve('https://github.com/carlorelli97/CarCode-Updates/releases/download/v8.5.44/'+name,path)
  assert sha(path.read_bytes())==digest,name
  return path
old=baseline('CarCode-update.zip','032479c7f603dff91b81ab2aae91c6811550ecfcf7e715b22c9187f48f4e482d')
full=baseline('CarCode_8.5.44.zip','96f893db31f384ae2330ef199c8f23f0dbae0593464815592d5fbf86e687fb6b')
src=here/'src'
if src.exists():shutil.rmtree(src)
base=zipfile.ZipFile(old)
base.extractall(src)
for file in src.rglob('*'):
 if file.suffix in ('.py','.pyw'):file.write_bytes(file.read_bytes().replace(b'\r\n',b'\n'))
delta=here/'layout.patch';delta.write_bytes(zlib.decompress(base64.b64decode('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')))
subprocess.run(['git','apply','--whitespace=nowarn',str(delta)],cwd=src,check=True)
oldver='8.5.44';version='8.5.45'
for name in ['carcode_modules/windows_pc.py']:
 p=src/name;p.write_bytes(p.read_bytes().replace(oldver.encode(),version.encode()))
up=src/'carcode_update.py';text=up.read_text(encoding='utf-8')
a=text.index('# __BUNDLED_START__\n')+len('# __BUNDLED_START__\n');b=text.index('# __BUNDLED_END__')
mods=ast.literal_eval(ast.parse(text[a:b]).body[0].value)
bundled={n:base64.b64encode(zlib.compress((src/n).read_bytes(),9)).decode('ascii') for n in sorted(mods)}
up.write_bytes((text[:a]+'_BUNDLED_COMPONENTS = '+repr(bundled)+'\n'+text[b:]).encode())
files={n:(src/n).read_bytes() for n in base.namelist()}
for n,raw in files.items():
 if n.endswith(('.py','.pyw')):compile(raw,n,'exec')
for n,z in bundled.items():assert zlib.decompress(base64.b64decode(z))==files[n],n
out=here/'release';out.mkdir(exist_ok=True)
raw=io.BytesIO()
with zipfile.ZipFile(raw,'w',zipfile.ZIP_DEFLATED) as z:
 for n,v in files.items():z.writestr(n,v)
payload=raw.getvalue()
m={'version':version,'base_version':'8.5.7','cumulative':True,'sha256':sha(payload),'files':{n:sha(v) for n,v in files.items()}}
meta=json.dumps(m,indent=2).encode()
(out/'CarCode-update.zip').write_bytes(payload);(out/'version.json').write_bytes(meta)
original=zipfile.ZipFile(full)
built=out/f'CarCode_{version}.zip'
with zipfile.ZipFile(built,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for i in original.infolist():
  n=i.filename
  if n.startswith('__pycache__/') or n.endswith('.pyc'):continue
  data=original.read(n)
  if n in ('patch.zip','CarCode-update.zip'):data=payload
  elif n in ('version.json','manifest.json'):data=meta
  elif n=='carcode_update.py':data=files[n]
  elif n=='aggiorna_tutto.py':
   assert b"'8.5.43','8.5.44'" in data
   data=data.replace(oldver.encode(),version.encode()).replace(b"'8.5.43','8.5.45'",b"'8.5.43','8.5.44','8.5.45'")
   compile(data,n,'exec')
  elif n.endswith('.bat') or n=='LEGGIMI.txt':data=data.replace(oldver.encode(),version.encode())
  z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.startswith('runtime/') else None)
with zipfile.ZipFile(built) as z:assert z.testzip() is None
print('Version',version,'files',len(files),'hash',m['sha256'])
