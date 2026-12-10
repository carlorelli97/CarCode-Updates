"""Use the two real app methods with native class spies and the old wrapper disabled."""
import ast, json, os, sys, tempfile, tkinter as tk, types, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from tkinter import filedialog as shell
from tkinter import filedialog as filedialog_module

src=Path(os.environ['LOCALAPPDATA'])/'CarCode'
assert (src/'CarCode.pyw').is_file(), 'Installazione Windows non trovata'
sys.path.insert(0,str(src))
from carcode_modules import dialoghi
from carcode_modules.prime import salva_output_distinti
app=next(n for n in ast.parse((src/'CarCode.pyw').read_text(encoding='utf-8')).body if isinstance(n,ast.ClassDef) and n.name=='App')
methods=[n for n in app.body if isinstance(n,ast.FunctionDef) and n.name in {'aggiungi_file','_chiedi_nomi_pdf'}]

class Cases(unittest.TestCase):
 def setUp(self):
    work=tempfile.TemporaryDirectory()
    self.addCleanup(work.cleanup)
    self.home=Path(work.name)
    self.desktop=self.home/'Desktop';self.desktop.mkdir()
    self.downloads=self.home/'Downloads';self.downloads.mkdir()
    self.app=types.SimpleNamespace(_in_elaborazione=False,_sorgenti_elaborazione=[],_acquisisci_pdf=Mock(),stato=Mock(),tk=Mock())
    self.dialogs=Mock(); self.msg=Mock()
    self.env={'_cc_sys':types.SimpleNamespace(platform='nonstandard-runtime'),
             'filedialog':self.dialogs,'messagebox':self.msg,'SKU_HOME':str(self.home),'Path':Path,'os':os,'json':json,'tk':tk}
    exec(compile(ast.Module(body=methods,type_ignores=[]),'CarCode.pyw','exec'),self.env)
    p=patch.object(dialoghi,'cartelle_pdf',return_value=(self.downloads,self.home,self.desktop))
    p.start(); self.addCleanup(p.stop)
 def call(self,n,*args):return self.env[n](self.app,*args)
 def test_open_never_uses_platform_gate_or_replaced_wrappers(self):
    f=(str(self.desktop/'Alpha.pdf'),str(self.desktop/'Beta.pdf'))
    native=Mock();native.show.return_value=f
    with patch.object(filedialog_module,'askopenfilenames',side_effect=AssertionError('wrong API')),patch.object(shell,'Open',return_value=native) as op:
       self.call('aggiungi_file')
    op.assert_called_once_with(master=self.app,parent=self.app,title='Aggiungi PDF',
       initialdir=str(self.downloads),multiple=True,filetypes=[('Documenti PDF','*.pdf')])
    self.app._acquisisci_pdf.assert_called_once_with(f)
    self.dialogs.scegli_pdf.assert_not_called()
    self.assertEqual(json.loads((self.home/'ultima_cartella_pdf.json').read_text())['cartella'],str(self.desktop))
 def test_open_stop_and_closes_safely(self):
    native=Mock();native.show.return_value=()
    with patch.object(shell,'Open',return_value=native) as op:
       self.app._in_elaborazione=True;self.call('aggiungi_file');op.assert_not_called()
       self.app._in_elaborazione=False;self.call('aggiungi_file');op.assert_called_once()
    self.app._acquisisci_pdf.assert_not_called()
 def test_failure_does_not_open_carcode_picker(self):
    native=Mock();native.show.side_effect=tk.TclError('unavailable')
    with patch.object(shell,'Open',return_value=native),patch.object(shell,'SaveAs',return_value=native):
       self.call('aggiungi_file')
       self.assertIsNone(self.call('_chiedi_nomi_pdf',{'normali':1}))
    self.dialogs.scegli_pdf.assert_not_called()
    self.dialogs.asksaveasfilename.assert_not_called()
    self.app._acquisisci_pdf.assert_not_called()
 def test_save_uses_native_separate_names_and_protects_files(self):
    taken=self.home/'Esiste.pdf';taken.write_bytes(b'preserve')
    standard=self.home/'Lista.pdf';prime=self.home/'Lista_PRIME.pdf'
    native=Mock();native.show.side_effect=[str(taken),str(standard),str(prime)]
    with patch.object(filedialog_module,'asksaveasfilename',side_effect=AssertionError('wrong API')),patch.object(shell,'SaveAs',return_value=native) as save:
       result=self.call('_chiedi_nomi_pdf',{'normali':3,'prime':1})
    self.assertEqual(result,{'normali':str(standard),'prime':str(prime)})
    self.assertEqual(taken.read_bytes(),b'preserve')
    self.assertEqual([x.kwargs['title'] for x in save.call_args_list],['Salva PDF Standard','Salva PDF Standard','Salva PDF Prime'])
    self.assertEqual([x.kwargs['initialdir'] for x in save.call_args_list],[str(self.desktop),str(self.desktop),str(self.home)])
    self.assertEqual(save.call_args_list[-1].kwargs['initialfile'],'Lista_PRIME.pdf')
    self.dialogs.asksaveasfilename.assert_not_called()
 def test_cancel_second_save_writes_nothing(self):
    output=self.home/'Lista.pdf';native=Mock();native.show.side_effect=[str(output),'']
    with patch.object(shell,'SaveAs',return_value=native):
       self.assertIsNone(self.call('_chiedi_nomi_pdf',{'normali':1,'prime':1}))
    self.assertFalse(output.exists())
if __name__=='__main__':unittest.main(verbosity=2)
