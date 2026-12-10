from pathlib import Path
import ast,base64,hashlib,io,json,zipfile,zlib,subprocess,urllib.request,shutil
here=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def baseline(name,digest):
  path=here/name
  if not path.exists():urllib.request.urlretrieve('https://github.com/carlorelli97/CarCode-Updates/releases/download/v8.5.43/'+name,path)
  assert sha(path.read_bytes())==digest,name
  return path
old=baseline('CarCode-update.zip','6ca811dfab586ba4c8aa943aa757aaef7d1ad0e940f0d983558a704b43f607e6')
full=baseline('CarCode_8.5.43.zip','f8829508c67482f01047d82e8b0a752e0d2ebfc71120ea66a0e72fefde87b017')
src=here/'src'
if src.exists():shutil.rmtree(src)
base=zipfile.ZipFile(old)
base.extractall(src)
for file in src.rglob('*'):
 if file.suffix in ('.py','.pyw'):file.write_bytes(file.read_bytes().replace(b'\r\n',b'\n'))
delta=here/'layout.patch';delta.write_bytes(zlib.decompress(base64.b64decode('eNqtV9ty2zYQffdXYJAHkxFFR3acOOpoxmliTzNtEjdu8+J4OBC5lFCBAAuAspVM+u3dJSmLVJTm0uDBpIm9YffswWo4HDJx8EzYZyaDuFzd7A0GAzbtfTk9ZcOjR9FjNqj/np7usfUyLi7EAjJpXZCkaYIvEYNb6XxiFpM/bAXhRpgElJmxCTMl6AB1S+Hn8V9G6o0ybz0nqRVuHqM8D/Gr4GhXpyaTejbhlc+HJ/hlWuU5WPo02vKTi0r5GLSYKghyqWDSeo+YUCrxcwsic22Ew60I4xsrPQT8nR5ietqA2El8HD88YmK5lIbhxjvNw73B16s+3FLtxetWLnY+A2sxPa2tnRKm8p+TEB4z72MLM8w/2ECJYpqJ8XZoFNi51MBKa1JwzrCLlZ8bvQ4sbAr+ZDSqS948u0WH2xRKz87qhzR67MAnzgtfuYD//obsZsZ7ySP+oigN7rxHKckywZZYrVymwgJu3js///n4+HE3Fbk1BcPtlBBQmKxS4GIlU9DvRWJ8ySQatJ7Vnxy0Xjf63Uh+a9R41BcOwqsH152ad1XegnUYKgY3A/zkbeBA5RFPlu1GIjXKKiU82uV9ZFDmBj/a6kOyenc8b1fjzX+0UAecnxTiNggusJuCy1//TH55/fIsPOA/i3RRlUlrj4fxTJlpcNdg9+P3ssTmWsBq0kCFleMypqiDEB9J4WUBUQZ1L01eYaBh33n3kI0zpkwqFJ60iSvWooCrk/Ho5JrJvA2WgXLAONpjmXQlImOK/ckb2B0/GD2InrBB/Rw92oW74PXlmbUGueKtUBW0708xr3Ja+eb/cCtNeABZCGwcOkUHLgg1RKOXEctMWhWg6dWlVi6FliSPAh6UgqTM8qCDGm0KidvELJkU1F0uhZmStVyJ+NZ+UleZSS09SiC5TdoojO043pj8r+XmiPq08m4SBPy5udHKiIxHGzvIkbTRnoF3zhN+pYvOQkvgFt6UvJOMsAtvLOaak0qsam5swSYTxm+kPjrk440grXvsFUa4BGSMUhkLlqE883NgF8/P2Y2xi1yZG2a0WrFA6lRVxPLsmbfq4KWQlUtZQakbYkIh9WHcN19zhl9IjZy35odNXZhwCJzGb1+vLeF6MxZuQfcSqRJsXb+MXnq8RPjT2UxWeiYpdB71DX5hdYDgkAN2gCH8NoMUqV+V4CZXndo3kTF+P0Yo8vC6UzVqvPHOJPwAHH915P8PywP27euzeGYdPGvj62xsMYcFX1ndvWFUHici/buSTrq0SRTptfx1SLx1hAR2OHocjZ7cERjSKLbMXGKaExKv9daZzU2XsDjnr/F6zpArpRZ0w7ISoa2RuorSr1iqhHM/ITXpFOjSIAEFYgmOZptm/KIGoqI6VmlvqnQOWYx2N05qiGPlP3zsXFpCLUWSGk0RQh8W2B0OXQi37o/OpW0UDi401rUTHbaU0FnlcAbh/xysc/+99PG9/b1zlmiU5nJtqMvvffVPktEliq1U9P2u00Fd3r8/rg6vQ+LDpwqnrjnmiAokWJshxBp2FzIcZMwbhhh4jliFeJNpTGlGNVsnWmPiUuHgbpbGqVbRS1CGYc2yODHpFrPO2Bk1UQJKTI2thzL42C2jZTgLRHhNT0GRHvYneRCKmpBfegxY2IzX/VlaHA7o80X9Em7fuG1HEbZjHHsCtLwtQgvzi1itoL9zM8fMMhrOx59eXnS+L2BzJ3W/ojLSjcPZoDnjDjZpjfeLv9PcJYls29tJP+0EBbcex1BM+oTX1Bz1CXyLtj9jq8PCDc7uiLn+kdPMgHVvX93V7pqmOSgwSp5cvHnx8qx2QRXCotR91xSTYX3ZnRYBoCGJel7L+TnVJJMIa1GU4sN+Y2u/Y2e/trPfKOzvf2yOElGRc2kLg/Nu/Rtkci5QIvz0hC1oqAjjvX8BLClM1w==')))
subprocess.run(['git','apply','--whitespace=nowarn',str(delta)],cwd=src,check=True)
oldver='8.5.43';version='8.5.44'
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
   assert b"'8.5.42','8.5.43'" in data
   data=data.replace(oldver.encode(),version.encode()).replace(b"'8.5.42','8.5.44'",b"'8.5.42','8.5.43','8.5.44'")
   compile(data,n,'exec')
  elif n.endswith('.bat') or n=='LEGGIMI.txt':data=data.replace(oldver.encode(),version.encode())
  z.writestr(n,data,compress_type=zipfile.ZIP_STORED if n.startswith('runtime/') else None)
with zipfile.ZipFile(built) as z:assert z.testzip() is None
print('Version',version,'files',len(files),'hash',m['sha256'])
