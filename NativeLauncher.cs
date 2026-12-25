using System; using System.IO; using System.Diagnostics; using System.Windows.Forms;
class NativeLauncher {
 [STAThread] static int Main(string[] args) {try {
 if(args.Length>1 || (args.Length==1 && args[0]!="--self-test"))return 2;
 bool test=args.Length==1;string root=AppDomain.CurrentDomain.BaseDirectory;
 string pythonDir=Environment.GetEnvironmentVariable("PQ_PYTHON_DIR") ?? Path.Combine(root,".venv","Scripts");
 string py=Path.Combine(pythonDir,test?"python.exe":"pythonw.exe");
 string script=Path.Combine(root,"pesquisador_desktop.py");
 if(!File.Exists(py)||!File.Exists(script))throw new IOException("Runtime local ou arquivo candidato ausente.");
 var start=new ProcessStartInfo(py,"-B \""+script+"\""+(test?" --health":""));start.WorkingDirectory=root;start.UseShellExecute=false;start.CreateNoWindow=true;
 using(var p=Process.Start(start)){p.WaitForExit();if(!test&&p.ExitCode!=0)throw new InvalidOperationException("Candidato encerrou com erro "+p.ExitCode);return p.ExitCode;}
 }catch(Exception e){if(args.Length==0)MessageBox.Show(e.Message,"Pesquisador-V4-Candidato - candidato isolado");return 1;}}
}
