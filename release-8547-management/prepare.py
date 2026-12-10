import ast, base64, hashlib, io, json, zipfile, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
import subprocess, tempfile, urllib.request
digest = lambda data: hashlib.sha256(data).hexdigest()
url='https://github.com/carlorelli97/CarCode-Updates/releases/download/v8.5.46/'
temp=tempfile.TemporaryDirectory()
scratch=Path(temp.name)
def baseline(name, expect):
    local=here/name
    path=local if local.exists() else scratch/name
    if not path.exists(): urllib.request.urlretrieve(url+name,path)
    assert digest(path.read_bytes())==expect,name
    return path
base_path=baseline('CarCode-update.zip','4ab06e1c4251652621550b88e6e9546eede8811a2e947a48e254969143098c9f')
full_path=baseline('CarCode_8.5.46.zip','a0d46437f174aaac71eaac727aa517237851d2602211240a541b8c2d843351ea')
src=scratch/'src'; src.mkdir()
with zipfile.ZipFile(base_path) as z:
    originals = {n:z.read(n) for n in z.namelist()}
    z.extractall(src)
for name in ('CarCode.pyw','carcode_modules/pack_pagina.py'):
    p=src/name;p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
patch=scratch/'management.patch'
patch.write_bytes((here/'management.patch').read_bytes().replace(b'\r\n',b'\n'))
subprocess.run(['git','-c','core.autocrlf=false','apply','--ignore-space-change','--whitespace=nowarn',str(patch)],cwd=src,check=True)
new = {name:(src/name).read_bytes() for name in ('carcode_modules/palmari_dispositivi.py',)}
files = originals | new
for name in ('CarCode.pyw','carcode_modules/windows_pc.py','carcode_modules/pack_pagina.py'):
    files[name]=(src/name).read_bytes().replace(b'8.5.46',b'8.5.47')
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
meta = {'version':'8.5.47','base_version':'8.5.7','cumulative':True,'sha256':digest(payload),
        'files':{n:digest(data) for n,data in sorted(files.items())}}
output = here/'release';output.mkdir(exist_ok=True)
(output/'CarCode-update.zip').write_bytes(payload)
(output/'version.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
outer=output/'CarCode_8.5.47.zip'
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
            assert b"'8.5.45','8.5.46'" in data
            data=data.replace(b'8.5.46',b'8.5.47').replace(b"'8.5.45','8.5.47'",b"'8.5.45','8.5.46','8.5.47'")
            compile(data,n,'exec')
        elif n.endswith('.bat') or n=='LEGGIMI.txt': data=data.replace(b'8.5.46',b'8.5.47')
        z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.startswith('runtime/') else None)
with zipfile.ZipFile(outer) as z:
    assert z.testzip() is None
    assert z.read('patch.zip')==payload and z.read('CarCode-update.zip')==payload
print('Version',meta['version'],len(files),'files',meta['sha256'])
