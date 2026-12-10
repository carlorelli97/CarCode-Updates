import ast, base64, hashlib, io, json, zipfile, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
import subprocess, tempfile, urllib.request
digest = lambda data: hashlib.sha256(data).hexdigest()
url='https://github.com/carlorelli97/CarCode-Updates/releases/download/v8.5.47/'
temp=tempfile.TemporaryDirectory()
scratch=Path(temp.name)
def baseline(name, expect):
    local=here/name
    path=local if local.exists() else scratch/name
    if not path.exists(): urllib.request.urlretrieve(url+name,path)
    assert digest(path.read_bytes())==expect,name
    return path
base_path=baseline('CarCode-update.zip','8121cba0fd98303ecea829471fee094215bb218ead9685544004b5c39d5fc12d')
full_path=baseline('CarCode_8.5.47.zip','f78957e20e51bcbc8f2e17b29188dbb2206978dc439b942ff8ec5094d2e4b81a')
src=scratch/'src'; src.mkdir()
with zipfile.ZipFile(base_path) as z:
    originals = {n:z.read(n) for n in z.namelist()}
    z.extractall(src)
only={'CarCode.pyw','carcode_modules/windows_pc.py','carcode_modules/palmari.py',
      'carcode_modules/manutenzione.py','carcode_modules/pack_pagina.py',
      'carcode_modules/palmari_dispositivi.py','carcode_modules/licenza_otp.py'}
for name in only:
    p=src/name
    p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
for fname in ('stop.patch','dispositivi.patch'):
    local=here/fname
    assert local.is_file(),fname
    patch=scratch/fname
    patch.write_bytes(local.read_bytes().replace(b'\r\n',b'\n'))
    subprocess.run(['git','-c','core.autocrlf=false','apply','--ignore-space-change','--whitespace=nowarn',str(patch)],cwd=src,check=True)
files = originals.copy()
new = {}
for name in only:
    v=(src/name).read_bytes()
    if name in ('CarCode.pyw','carcode_modules/windows_pc.py'):v=v.replace(b'8.5.47',b'8.5.48')
    files[name]=v
for patchfile in src.glob('carcode_modules/palmari_*.py'):
    name='carcode_modules/'+patchfile.name
    if name not in files: new[name]=patchfile.read_bytes()
files.update(new)
up = originals['carcode_update.py'].decode().replace('\r\n','\n')
a = up.index('# __BUNDLED_START__\n') + len('# __BUNDLED_START__\n')
b = up.index('# __BUNDLED_END__')
mods = set(ast.literal_eval(ast.parse(up[a:b]).body[0].value)) | set(new)
bundle = {n:base64.b64encode(zlib.compress(files[n],9)).decode() for n in sorted(mods)}
files['carcode_update.py'] = (up[:a]+'_BUNDLED_COMPONENTS = '+repr(bundle)+'\n'+up[b:]).encode()
for n, data in files.items():
    if n.endswith(('.py','.pyw')): compile(data,n,'exec')
archive = io.BytesIO()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for n,data in sorted(files.items()): z.writestr(zipfile.ZipInfo(n),data,compress_type=zipfile.ZIP_DEFLATED)
payload = archive.getvalue()
meta = {'version':'8.5.48','base_version':'8.5.7','cumulative':True,'sha256':digest(payload),
        'files':{n:digest(data) for n,data in sorted(files.items())}}
output = here/'release';output.mkdir(exist_ok=True)
(output/'CarCode-update.zip').write_bytes(payload)
(output/'version.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
outer=output/'CarCode_8.5.48.zip'
meta_json=(output/'version.json').read_bytes()
with zipfile.ZipFile(full_path) as old, zipfile.ZipFile(outer,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for item in old.infolist():
        n=item.filename
        if n.startswith('__pycache__/') or n.endswith('.pyc'): continue
        data=old.read(n)
        if n in ('patch.zip','CarCode-update.zip'): data=payload
        elif n in ('manifest.json','version.json'): data=meta_json
        elif n=='carcode_update.py': data=files[n]
        elif n=='aggiorna_tutto.py':
            assert b"'8.5.46','8.5.47'" in data
            data=data.replace(b'8.5.47',b'8.5.48').replace(b"'8.5.46','8.5.48'",b"'8.5.46','8.5.47','8.5.48'")
            compile(data,n,'exec')
        elif n.endswith('.bat') or n=='LEGGIMI.txt': data=data.replace(b'8.5.47',b'8.5.48')
        z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.startswith('runtime/') else None)
with zipfile.ZipFile(outer) as z:
    assert z.testzip() is None
    assert z.read('patch.zip')==payload and z.read('CarCode-update.zip')==payload
print('Version',meta['version'],len(files),'files',meta['sha256'])
