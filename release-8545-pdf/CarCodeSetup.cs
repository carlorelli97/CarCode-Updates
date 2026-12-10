using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
[assembly: AssemblyTitle("CarCode - Installazione Windows")]
[assembly: AssemblyProduct("CarCode")]
[assembly: AssemblyCompany("CarCode")]
[assembly: AssemblyVersion("8.5.45.0")]
[assembly: AssemblyFileVersion("8.5.45.0")]
internal static class CarCodeSetup {
    internal const string PayloadHash = "c310f29ed3cc1fa653bf07a383a2b3559b16097ff878b4811461f404793cd4a7";
    internal static string Local {
        get { return Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData); }
    }
    internal static bool Installed {
        get {
            string root=Path.Combine(Local,"CarCode");
            return (File.Exists(Path.Combine(root,"CarCode.pyw")) || File.Exists(Path.Combine(root,"carcode_version.json"))) &&
                   !File.Exists(Path.Combine(root,".carcode-first-install-8525.json"));
        }
    }
    internal static void Install(string log) {
        if (!Environment.Is64BitOperatingSystem) throw new InvalidOperationException("Serve Windows a 64 bit.");
        if (Installed) throw new InvalidOperationException("CarCode è già installato. Aprilo e premi Aggiorna ora.");
        if (String.IsNullOrWhiteSpace(Local)) throw new InvalidOperationException("Profilo Windows non disponibile.");
        string stage=Path.Combine(Path.GetTempPath(),"CarCodeSetup-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(stage);
        try {
            string archive=Path.Combine(stage,"payload.zip"), directory=Path.Combine(stage,"files");
            using (var src=Assembly.GetExecutingAssembly().GetManifestResourceStream("CarCodePayload"))
            using (var dest=File.Create(archive)) {
                if (src==null) throw new InvalidDataException("Pacchetto incluso mancante.");
                src.CopyTo(dest);
            }
            using (var source=File.OpenRead(archive))
            using (var sha=SHA256.Create()) {
                string hash=BitConverter.ToString(sha.ComputeHash(source)).Replace("-","");
                if (!String.Equals(hash,PayloadHash,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Pacchetto danneggiato. Scarica di nuovo CarCode dal sito ufficiale.");
            }
            ZipFile.ExtractToDirectory(archive,directory);
            // The one visible Install button substitutes only our own batch confirmation.
            // Windows' signature and installer checks are not changed.
            var start=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"cmd.exe"),"/d /c Installa_Tutto.bat") {
                WorkingDirectory=directory, UseShellExecute=false, CreateNoWindow=true,
                RedirectStandardInput=true, RedirectStandardOutput=true, RedirectStandardError=true
            };
            using (var output=TextWriter.Synchronized(File.CreateText(log)))
            using (var process=new Process()) {
                process.StartInfo=start;
                process.OutputDataReceived+=delegate(object o,DataReceivedEventArgs e) { if(e.Data!=null) output.WriteLine(e.Data); };
                process.ErrorDataReceived+=delegate(object o,DataReceivedEventArgs e) { if(e.Data!=null) output.WriteLine(e.Data); };
                if(!process.Start()) throw new InvalidOperationException("Avvio installazione non riuscito.");
                process.BeginOutputReadLine(); process.BeginErrorReadLine();
                process.StandardInput.WriteLine("S"); process.StandardInput.Close();
                process.WaitForExit();
                if(process.ExitCode!=0 || !Installed ||
                   !File.Exists(Path.Combine(Local,"CarCode",".venv","Scripts","pythonw.exe")))
                    throw new InvalidOperationException("Installazione non completata. Puoi inviare il registro all’assistenza.");
            }
        } finally {
            try { Directory.Delete(stage,true); } catch (IOException) {} catch (UnauthorizedAccessException) {}
        }
    }
    internal static string NewLog() {
        string p=Path.Combine(Local,"CarCode_Setup_Logs");
        Directory.CreateDirectory(p);
        return Path.Combine(p,"CarCodeSetup-"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+"-"+Guid.NewGuid().ToString("N").Substring(0,8)+".txt");
    }
    [STAThread] static void Main() {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var form = new Form { Text="Installa CarCode", ClientSize=new Size(512,225), StartPosition=FormStartPosition.CenterScreen,
            MaximizeBox=false, MinimizeBox=false, FormBorderStyle=FormBorderStyle.FixedDialog, AutoScaleMode=AutoScaleMode.Font };
        var logo = new Label { Text="CarCode per Windows", AutoSize=true, Left=24, Top=24, Font=new Font("Segoe UI", 19, FontStyle.Bold) };
        var state = new Label { Text="Installa CarCode su questo PC. Python è già incluso.", Left=27, Top=75, Width=455, Height=58, Font=new Font("Segoe UI", 10) };
        var bar = new ProgressBar { Left=27, Top=139, Width=454, Height=12, Style=ProgressBarStyle.Marquee, Visible=false };
        var install = new Button { Text="Installa", Width=120, Height=36, Left=233, Top=169 };
        var close = new Button { Text="Chiudi", Width=120, Height=36, Left=361, Top=169 };
        bool running=false, succeeded=false;
        close.Click+=delegate { form.Close(); };
        form.FormClosing+=delegate(object sender,FormClosingEventArgs e) { if(running) e.Cancel=true; };
        install.Click+=async delegate {
            if(succeeded || Installed) {
                try {
                    string root=Path.Combine(Local,"CarCode");
                    Process.Start(new ProcessStartInfo(Path.Combine(root,".venv","Scripts","pythonw.exe"),
                        "\"" + Path.Combine(root,"CarCode.pyw") + "\"") { WorkingDirectory=root, UseShellExecute=false });
                    form.Close();
                } catch (Exception e) { MessageBox.Show(form,e.Message,"CarCode"); }
                return;
            }
            running=true; install.Enabled=false; close.Enabled=false; bar.Visible=true;
            state.Text="Installazione in corso. Tieni aperta questa finestra.";
            string log=null;
            try {
                log=NewLog();
                await Task.Run(delegate { Install(log); });
                succeeded=true; state.Text="CarCode è installato. Al primo avvio inserisci il codice aziendale.";
                install.Text="Apri CarCode";
            } catch (Exception e) {
                state.Text=e.Message;
                if(log!=null && File.Exists(log)) MessageBox.Show(form,e.Message+"\n\nRegistro:\n"+log,"CarCode",MessageBoxButtons.OK,MessageBoxIcon.Warning);
            } finally { running=false; bar.Visible=false; install.Enabled=true; close.Enabled=true; }
        };
        if(Installed) {
            state.Text="CarCode è già installato. Aprilo e premi Aggiorna ora per cercare nuove versioni.";
            install.Text="Apri CarCode";
        }
        form.Controls.AddRange(new Control[]{logo,state,bar,install,close});
        form.AcceptButton=install; form.CancelButton=close;
        Application.Run(form);
    }
}
