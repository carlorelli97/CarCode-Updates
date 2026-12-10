"""Contract tests for the actual app entry points under a mocked Windows picker."""
import ast
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
from tkinter import filedialog as explorer
home=Path(__file__).parent
sys.path.insert(0,str(home/'src'))
from carcode_modules import dialoghi
from carcode_modules.prime import salva_output_distinti

SOURCE=(home/'src'/'CarCode.pyw').read_text(encoding='utf-8')
PARSED=ast.parse(SOURCE)
APP=next(n for n in PARSED.body if isinstance(n,ast.ClassDef) and n.name=='App')
METHODS=[n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name in {'aggiungi_file','_chiedi_nomi_pdf'}]
class Checks(unittest.TestCase):
 def setUp(self):
    work=tempfile.TemporaryDirectory()
    self.addCleanup(work.cleanup)
    self.home=Path(work.name)
    self.desktop=self.home/'Custom Desktop'
    self.downloads=self.home/'Downloads'
    self.documents=self.home/'Documents'
    for p in (self.desktop,self.downloads,self.documents):p.mkdir()
    self.platform=types.SimpleNamespace(platform='win32')
    self.custom=Mock()
    self.messages=Mock()
    self.locals={'_cc_sys':self.platform,'filedialog':self.custom,'messagebox':self.messages,
                'SKU_HOME':str(self.home),'Path':Path,'os':os,'json':json}
    exec(compile(ast.Module(body=METHODS,type_ignores=[]),'CarCode.pyw','exec'),self.locals)
    self.app=types.SimpleNamespace(_in_elaborazione=False, _sorgenti_elaborazione=[],_acquisisci_pdf=Mock(),stato=Mock())
    p=patch.object(dialoghi,'cartelle_pdf',return_value=(self.downloads,self.documents,self.desktop))
    p.start(); self.addCleanup(p.stop)
 def call(self,name,*args):return self.locals[name](self.app,*args)
 def test_open_native_multiple_correct_parent_filter_and_remembered_folder(self):
    first=str(self.desktop/'First.pdf'); second=str(self.desktop/'Second.PDF')
    with patch.object(explorer,'askopenfilenames',side_effect=[(first,second),()]) as win:
      self.call('aggiungi_file')
      expected={'parent':self.app,'title':'Aggiungi PDF','initialdir':str(self.downloads),'filetypes':[('Documenti PDF','*.pdf')]}
      win.assert_called_once_with(**expected)
      self.app._acquisisci_pdf.assert_called_once_with((first,second))
      self.assertEqual(json.loads((self.home/'ultima_cartella_pdf.json').read_text())['cartella'],str(self.desktop))
      self.call('aggiungi_file')
      self.assertEqual(win.call_args.kwargs['initialdir'],str(self.desktop))
      self.assertEqual(self.app._acquisisci_pdf.call_count,1)
    self.custom.scegli_pdf.assert_not_called()
 def test_working_state_does_not_open_picker(self):
    self.app._in_elaborazione=True
    with patch.object(explorer,'askopenfilenames') as win:self.call('aggiungi_file')
    win.assert_not_called(); self.app._acquisisci_pdf.assert_not_called()
 def test_standard_prime_native_names_and_dirs(self):
    target=self.downloads/'Lista.pdf'; second=target.with_name('Lista_PRIME.pdf')
    with patch.object(explorer,'asksaveasfilename',side_effect=[str(target),str(second)]) as win:
      self.assertEqual(self.call('_chiedi_nomi_pdf',{'normali':9,'prime':3}),
                       {'normali':str(target),'prime':str(second)})
    labels=[call.kwargs['title'] for call in win.call_args_list]
    self.assertEqual(labels,['Salva PDF Standard','Salva PDF Prime'])
    self.assertEqual([call.kwargs['initialdir'] for call in win.call_args_list],[str(self.desktop),str(self.downloads)])
    self.assertEqual([call.kwargs['initialfile'] for call in win.call_args_list],['File di stampa.pdf','Lista_PRIME.pdf'])
    for call in win.call_args_list:
      self.assertEqual(call.kwargs['filetypes'],[('PDF','*.pdf')])
      self.assertEqual(call.kwargs['defaultextension'],'.pdf')
      self.assertIs(call.kwargs['confirmoverwrite'],False)
      self.assertIs(call.kwargs['parent'],self.app)
    self.custom.asksaveasfilename.assert_not_called()
 def test_cancel_second_writes_nothing(self):
    dst=self.home/'Lista.pdf'
    with patch.object(explorer,'asksaveasfilename',side_effect=[str(dst),'']):
      self.assertIsNone(self.call('_chiedi_nomi_pdf',{'normali':1,'prime':1}))
    self.assertFalse(dst.exists())
 def test_both_original_and_existing_guarded_and_prime_names_checked(self):
    original=self.home/'Original.pdf'
    self.app._sorgenti_elaborazione=[str(original)]
    taken=self.home/'Already_PRIME.pdf';taken.write_bytes(b'preserve')
    with patch.object(explorer,'asksaveasfilename',side_effect=[str(original),str(taken),str(self.home/'Bad.pdf'),str(self.home/'Correct_PRIME.pdf')]) as win:
      self.assertEqual(self.call('_chiedi_nomi_pdf',{'normali':0,'prime':1}),{'prime':str(self.home/'Correct_PRIME.pdf')})
      self.assertEqual(win.call_count,4)
      self.assertEqual(win.call_args_list[0].kwargs['initialfile'],'File di stampa_PRIME.pdf')
    self.assertEqual(self.messages.showerror.call_count,3)
    self.assertEqual(taken.read_bytes(),b'preserve')
 def test_non_windows_fallback_keeps_carcode_chooser(self):
    self.platform.platform='linux'
    self.custom.scegli_pdf.return_value=(str(self.home/'Linux.pdf'),)
    self.custom.asksaveasfilename.return_value=str(self.home/'Safe.pdf')
    with patch.object(explorer,'askopenfilenames') as op,patch.object(explorer,'asksaveasfilename') as sv:
      self.call('aggiungi_file');self.call('_chiedi_nomi_pdf',{'normali':1})
      op.assert_not_called();sv.assert_not_called()
    self.custom.scegli_pdf.assert_called_once()
    self.custom.asksaveasfilename.assert_called_once()
 def test_worker_still_protects_if_race_creates_second_destination(self):
    std=self.home/'TempStandard';prime=self.home/'TempPrime'
    std.write_bytes(b'DATA STANDARD');prime.write_bytes(b'DATA PRIME')
    out=self.home/'Standard.pdf'; already=self.home/'Standard_PRIME.pdf'
    already.write_bytes(b'DO NOT OVERWRITE')
    with self.assertRaises(FileExistsError):salva_output_distinti(std,prime,{'normali':1,'prime':1},{'normali':out,'prime':already})
    self.assertFalse(out.exists())
    self.assertEqual(already.read_bytes(),b'DO NOT OVERWRITE')
if __name__=='__main__':unittest.main(verbosity=2)
