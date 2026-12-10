"""Check the real PDF page and the existing SKU page on compact screens."""
import os,runpy,sys,tempfile
from pathlib import Path
import tkinter as tk
from unittest.mock import patch

source=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).parent/'src'
with tempfile.TemporaryDirectory() as d:
    base=Path(d)
    os.environ.update(APPDATA=str(base/'appdata'),LOCALAPPDATA=str(base/'local'),
                      CARCODE_COLLAUDO_ISOLATO='1',CARCODE_MODALITA_SICURA='1')
    sys.path.insert(0,str(source))
    from carcode_modules import dialoghi
    ns=runpy.run_path(str(source/'CarCode.pyw'),run_name='test_pdf_sku_compacto')
    ns['App']._offri_google_prima_attivazione=lambda self:None
    ns['App']._recupera_lavoro=lambda self:None
    original_info=dialoghi.dialogs.showinfo
    with patch.object(dialoghi.dialogs,'showinfo',side_effect=lambda title,*a,**k:None if title=='Modalità protetta' else original_info(title,*a,**k)):
        app=ns['App']()
        def controls(w):
            for x in w.winfo_children():
                yield x
                yield from controls(x)
        def label(w):
            try:return str(w.cget('text'))
            except (ValueError,AttributeError,tk.TclError):return ''
        def labels(page):
            return {label(w) for w in controls(page) if w.winfo_viewable()}
        try:
            app.state('normal')
            app.geometry('960x625+40+40')
            app._dashboard_page('pdf')
            app.update()
            use=str(base/'Sorgente stampa.csv');app.varianti.set(use)
            page=labels(app._pdf_page)
            assert all(x in page for x in ('02   OPZIONI DI STAMPA','Dimensione testo SKU','Organizza ordini STANDARD','Organizza ordini PRIME','+  Aggiungi PDF')),page
            assert not page.intersection({'File varianti SKU','Sfoglia','Gestisci SKU e sincronizzazione Google','Scegli file per la stampa'}),page
            bound_entries=[]
            for w in controls(app._pdf_page):
                try:
                    if w.winfo_viewable() and str(w.cget('textvariable'))==str(app.varianti):bound_entries.append(w)
                except (ValueError,AttributeError,tk.TclError):pass
            assert not bound_entries
            app.apri_archivio_sku()
            app.update()
            archive=app._sku_window
            button=next(w for w in controls(archive) if label(w)=='Scegli file per la stampa')
            assert button.winfo_viewable()
            assert app.varianti.get()==use
            selected=str(base/'Nuova variante.csv'); selected_name=Path(selected).name
            with patch.object(dialoghi.filedialog,'askopenfilename',return_value=selected) as picker:
                button.invoke()
                assert picker.call_args.kwargs['parent'] is archive
            assert app.varianti.get()==selected
            current=[]
            for w in controls(archive):
                try:
                    var=w.cget('textvariable')
                    if var and w.winfo_viewable():current.append(str(w.getvar(str(var))))
                except (ValueError,AttributeError,tk.TclError):pass
            assert selected_name in current and selected not in current
            print('PASS: pagina PDF compatta, opzioni di stampa intatte, file SKU selezionato e mostrato solo nel suo archivio.')
        finally:
            app._closing_app=True
            for timer in app.tk.splitlist(app.tk.call('after','info')):app.tk.call('after','cancel',timer)
            app.destroy()
