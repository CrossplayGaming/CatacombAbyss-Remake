// Tiny launcher for the Catacomb Abyss remake: starts the UZDoom engine on our
// standalone IPK3 from the launcher's own folder and waits for it to exit (so
// the single-file exe's temp extraction isn't cleaned up mid-game). A WinExe,
// so no console window appears. Extra command-line args pass straight through.
//
// Config isolation: when NOT running portable (no uzdoom_portable.ini beside
// the launcher), the game gets its OWN config + saves under Documents\My Games\
// Catacomb Abyss -- never the user's shared global UZDoom config. A fresh
// per-game config lets the IPK3's DEFCVARS/DEFBINDS seed properly (freelook
// off, the Catacomb key binds), instead of inheriting whatever the global
// config had.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;

class Launcher
{
    static void Main(string[] args)
    {
        string dir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        var sb = new StringBuilder("-iwad \"catacomb.ipk3\"");

        if (!File.Exists(Path.Combine(dir, "uzdoom_portable.ini")))
        {
            string home = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),
                "My Games", "Catacomb Abyss");
            try { Directory.CreateDirectory(home); } catch { }
            sb.Append(" -config \"").Append(Path.Combine(home, "settings.ini"))
              .Append("\" -savedir \"").Append(home).Append('"');
        }

        foreach (var a in args)
            sb.Append(" \"").Append(a).Append('"');

        var psi = new ProcessStartInfo
        {
            FileName = Path.Combine(dir, "uzdoom.exe"),
            Arguments = sb.ToString(),
            WorkingDirectory = dir,
            UseShellExecute = false
        };
        try
        {
            var p = Process.Start(psi);
            if (p != null) p.WaitForExit();
        }
        catch (Exception e)
        {
            System.Windows.Forms.MessageBox.Show(
                "Could not start the game engine (uzdoom.exe).\n\n" + e.Message,
                "Catacomb Abyss");
        }
    }
}
