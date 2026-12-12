using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using Android.App;
using Android.Content;
using Android.Graphics;
using Android.OS;
using Android.Runtime;
using Android.Views;
using Android.Widget;

namespace OpenRA.Android
{
	/// <summary>
	/// OpenRA Touch crash reporter. Writes a text report to the public Downloads folder (MediaStore, no permission needed)
	/// and shows it full-screen, either straight away (managed crash on the game thread) or on the next launch
	/// (crashes on other threads, Java crashes, native crashes and ANRs found through ApplicationExitInfo).
	/// </summary>
	public static class CrashReporter
	{
		const string PendingFile = "pending-crash.txt";
		const string PrefsName = "openra_touch_crash";
		const string PrefLastExitTimestamp = "last_exit_ts";

		static Context context;
		static string supportDir;
		static int handling;
		static bool installed;

		public static void Install(Context ctx)
		{
			if (installed)
				return;

			installed = true;
			context = ctx;
			AppDomain.CurrentDomain.UnhandledException += (_, e) =>
				SaveOnly("Unhandled .NET exception (" + (e.IsTerminating ? "terminating" : "non-terminating") + ")", e.ExceptionObject?.ToString());
			AndroidEnvironment.UnhandledExceptionRaiser += (_, e) => SaveOnly("Unhandled Android/.NET exception", e.Exception?.ToString());
			System.Threading.Tasks.TaskScheduler.UnobservedTaskException += (_, e) =>
			{
				try { Log.Write("exception", "Unobserved task exception: " + e.Exception); } catch { }
				e.SetObserved();
			};

			try
			{
				var previous = Java.Lang.Thread.DefaultUncaughtExceptionHandler;
				Java.Lang.Thread.DefaultUncaughtExceptionHandler = new JavaHandler(previous);
			}
			catch { }
		}

		public static void SetSupportDir(string dir) { supportDir = dir; }

		sealed class JavaHandler : Java.Lang.Object, Java.Lang.Thread.IUncaughtExceptionHandler
		{
			readonly Java.Lang.Thread.IUncaughtExceptionHandler previous;
			public JavaHandler(Java.Lang.Thread.IUncaughtExceptionHandler previous) { this.previous = previous; }

			public void UncaughtException(Java.Lang.Thread t, Java.Lang.Throwable e)
			{
				string trace;
				try
				{
					var sw = new Java.IO.StringWriter();
					e.PrintStackTrace(new Java.IO.PrintWriter(sw));
					trace = sw.ToString();
				}
				catch { trace = e?.ToString(); }

				SaveOnly("Unhandled Java exception on thread " + t?.Name, trace);
				previous?.UncaughtException(t, e);
			}
		}

		// ---------- report building ----------
		static string Header(string title)
		{
			var sb = new StringBuilder();
			sb.AppendLine("OpenRA Touch crash report");
			sb.AppendLine("What happened: " + title);
			sb.AppendLine("Time: " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss zzz", System.Globalization.CultureInfo.InvariantCulture));
			try
			{
				var pi = context.PackageManager.GetPackageInfo(context.PackageName, 0);
				sb.AppendLine($"App: {context.PackageName} {pi.VersionName} (code {pi.LongVersionCode})");
			}
			catch { }

			try { sb.AppendLine("Engine: " + Game.EngineVersion); } catch { }
			sb.AppendLine($"Device: {Build.Manufacturer} {Build.Model} ({Build.Device}), Android {Build.VERSION.Release} (SDK {(int)Build.VERSION.SdkInt})");
			try { sb.AppendLine("ABIs: " + string.Join(", ", Build.SupportedAbis ?? [])); } catch { }
			try { sb.AppendLine("Page size: " + global::Android.Systems.Os.Sysconf(global::Android.Systems.OsConstants.ScPagesize)); } catch { }
			try
			{
				var dm = context.Resources.DisplayMetrics;
				sb.AppendLine($"Display: {dm.WidthPixels}x{dm.HeightPixels} @ {dm.DensityDpi} dpi");
			}
			catch { }

			try
			{
				var am = (ActivityManager)context.GetSystemService(Context.ActivityService);
				var mi = new ActivityManager.MemoryInfo();
				am.GetMemoryInfo(mi);
				sb.AppendLine($"Memory: {mi.AvailMem / 1048576} MB free of {mi.TotalMem / 1048576} MB, low={mi.LowMemory}");
			}
			catch { }

			try { sb.AppendLine("Build fingerprint: " + Build.Fingerprint); } catch { }
			try
			{
				var gs = Game.Settings?.Graphics;
				if (gs != null)
					sb.AppendLine($"Settings: UIScale={gs.UIScale} GLProfile={gs.GLProfile} Mod={Game.ModData?.Manifest?.Id}");
			}
			catch { }

			sb.AppendLine();
			return sb.ToString();
		}

		static string LogTails(int linesPerFile = 200, int maxTotalLines = 900)
		{
			var sb = new StringBuilder();
			try
			{
				var dir = supportDir != null ? System.IO.Path.Combine(supportDir, "Logs") : null;
				if (dir == null || !Directory.Exists(dir))
					return "(no OpenRA log folder found)\n";

				var total = 0;
				var files = new DirectoryInfo(dir).GetFiles("*.log").OrderByDescending(f => f.Name.StartsWith("exception", StringComparison.Ordinal))
					.ThenByDescending(f => f.LastWriteTimeUtc);
				foreach (var f in files)
				{
					if (total >= maxTotalLines)
						break;

					string[] lines;
					try
					{
						using var fs = new FileStream(f.FullName, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
						using var sr = new StreamReader(fs);
						lines = sr.ReadToEnd().Split('\n');
					}
					catch (Exception ex) { lines = ["(could not read: " + ex.Message + ")"]; }

					var take = Math.Min(linesPerFile, maxTotalLines - total);
					sb.AppendLine($"===== {f.Name} (last {Math.Min(take, lines.Length)} of {lines.Length} lines, modified {f.LastWriteTime:yyyy-MM-dd HH:mm:ss}) =====");
					foreach (var l in lines.Skip(Math.Max(0, lines.Length - take)))
						sb.AppendLine(l.TrimEnd('\r'));
					total += take;
				}
			}
			catch (Exception ex) { sb.AppendLine("(log collection failed: " + ex.Message + ")"); }

			return sb.ToString();
		}

		public static string BuildReport(string title, string details)
		{
			return Header(title) + "----- Error -----\n" + (details ?? "(no details)") + "\n\n----- OpenRA logs -----\n" + LogTails();
		}

		// ---------- saving ----------
		static string SaveToDownloads(string report)
		{
			var name = "openra-touch-crash-" + DateTime.Now.ToString("yyyyMMdd-HHmmss", System.Globalization.CultureInfo.InvariantCulture) + ".txt";
			try
			{
				if ((int)Build.VERSION.SdkInt >= 29)
				{
					var values = new ContentValues();
					values.Put("_display_name", name);
					values.Put("mime_type", "text/plain");
					values.Put("relative_path", global::Android.OS.Environment.DirectoryDownloads);
					var uri = context.ContentResolver.Insert(global::Android.Provider.MediaStore.Downloads.ExternalContentUri, values);
					if (uri != null)
					{
						using var os = context.ContentResolver.OpenOutputStream(uri);
						var bytes = Encoding.UTF8.GetBytes(report);
						os.Write(bytes, 0, bytes.Length);
						return "Downloads/" + name;
					}
				}
			}
			catch (Exception ex)
			{
				Console.WriteLine("[CrashReporter] MediaStore save failed: " + ex.Message);
			}

			try
			{
				var dir = context.GetExternalFilesDir(null)?.AbsolutePath ?? context.FilesDir.AbsolutePath;
				var path = System.IO.Path.Combine(dir, name);
				File.WriteAllText(path, report);
				return path;
			}
			catch { return null; }
		}

		static void SaveOnly(string title, string details)
		{
			if (Interlocked.Exchange(ref handling, 1) == 1)
				return;

			try
			{
				var report = BuildReport(title, details);
				var where = SaveToDownloads(report);
				File.WriteAllText(System.IO.Path.Combine(context.FilesDir.AbsolutePath, PendingFile), (where ?? "") + "\n" + report);
				MarkExitInfoSeen();
			}
			catch { }
			finally { handling = 0; }
		}

		/// <summary>Called from the game thread's catch block: save, then show at once (blocks until dismissed).</summary>
		public static void ReportAndShow(Exception ex)
		{
			var report = BuildReport("The game stopped with an error", ex?.ToString());
			var where = SaveToDownloads(report);
			MarkExitInfoSeen();
			ShowDialog("OpenRA Touch hit an error", where, report, false);
		}

		static void MarkExitInfoSeen()
		{
			try
			{
				var prefs = context.GetSharedPreferences(PrefsName, FileCreationMode.Private);
				prefs.Edit().PutLong(PrefLastExitTimestamp, Java.Lang.JavaSystem.CurrentTimeMillis()).Apply();
			}
			catch { }
		}

		static string ExtractStrings(Stream s, int maxLines)
		{
			if (s == null)
				return null;

			using var ms = new MemoryStream();
			s.CopyTo(ms);
			var data = ms.ToArray();
			var text = Encoding.UTF8.GetString(data);
			var printable = text.Count(c => c == '\n' || c == '\t' || (c >= ' ' && c < 127));
			if (data.Length > 0 && printable > text.Length * 0.9)
				return string.Join("\n", text.Split('\n').Take(maxLines));

			// Native tombstones are protobuf: pull out readable runs (function names, library paths, signal info).
			var outLines = new List<string>();
			var cur = new StringBuilder();
			foreach (var b in data)
			{
				if (b >= 32 && b < 127)
					cur.Append((char)b);
				else
				{
					if (cur.Length >= 6)
						outLines.Add(cur.ToString());
					cur.Clear();
					if (outLines.Count >= maxLines)
						break;
				}
			}

			return string.Join("\n", outLines);
		}

		/// <summary>On launch: show a pending report or a new crash/ANR from ApplicationExitInfo. Returns true when the user chose "sound off".</summary>
		public static bool ShowPendingIfAny()
		{
			try
			{
				var pending = System.IO.Path.Combine(context.FilesDir.AbsolutePath, PendingFile);
				if (File.Exists(pending))
				{
					var content = File.ReadAllText(pending);
					File.Delete(pending);
					var nl = content.IndexOf('\n');
					var where = nl > 0 ? content[..nl] : null;
					var report = nl >= 0 ? content[(nl + 1)..] : content;
					return ShowDialog("OpenRA Touch crashed last time", where, report, true);
				}

				if ((int)Build.VERSION.SdkInt < 30)
					return false;

				var prefs = context.GetSharedPreferences(PrefsName, FileCreationMode.Private);
				var lastSeen = prefs.GetLong(PrefLastExitTimestamp, 0);
				var am = (ActivityManager)context.GetSystemService(Context.ActivityService);
				var infos = am.GetHistoricalProcessExitReasons(null, 0, 5);
				if (infos == null || infos.Count == 0)
					return false;

				var newest = infos.OrderByDescending(i => i.Timestamp).First();
				prefs.Edit().PutLong(PrefLastExitTimestamp, Math.Max(lastSeen, newest.Timestamp)).Apply();
				if (lastSeen == 0 || newest.Timestamp <= lastSeen)
					return false;

				var reason = (int)newest.Reason;
				string kind = reason switch
				{
					4 => "Java/.NET crash (REASON_CRASH)",
					5 => "Native crash (REASON_CRASH_NATIVE)",
					6 => "App not responding (REASON_ANR)",
					3 => "Low memory kill (REASON_LOW_MEMORY)",
					7 => "Initialization failure (REASON_INITIALIZATION_FAILURE)",
					_ => null
				};
				if (kind == null)
					return false;

				var sb = new StringBuilder();
				sb.AppendLine($"Exit reason: {kind}, status {newest.Status}, at {DateTimeOffset.FromUnixTimeMilliseconds(newest.Timestamp).ToLocalTime():yyyy-MM-dd HH:mm:ss}");
				sb.AppendLine("Description: " + newest.Description);
				sb.AppendLine($"PSS {newest.Pss / 1024} MB, RSS {newest.Rss / 1024} MB");
				try
				{
					using var trace = newest.TraceInputStream;
					var t = ExtractStrings(trace, 160);
					if (!string.IsNullOrEmpty(t))
						sb.AppendLine("\n----- System trace (excerpt) -----\n" + t);
				}
				catch (Exception ex) { sb.AppendLine("(trace unavailable: " + ex.Message + ")"); }

				var full = BuildReport("Previous run ended: " + kind, sb.ToString());
				var saved = SaveToDownloads(full);
				return ShowDialog("OpenRA Touch crashed last time", saved, full, true);
			}
			catch (Exception ex)
			{
				Console.WriteLine("[CrashReporter] ShowPendingIfAny failed: " + ex);
				return false;
			}
		}

		// ---------- UI ----------
		static Activity GetActivity()
		{
			try
			{
				var classRef = JNIEnv.FindClass("org/libsdl/app/SDLActivity");
				var m = JNIEnv.GetStaticMethodID(classRef, "getContext", "()Landroid/content/Context;");
				var ptr = JNIEnv.CallStaticObjectMethod(classRef, m);
				return Java.Lang.Object.GetObject<Activity>(ptr, JniHandleOwnership.DoNotTransfer);
			}
			catch { return null; }
		}

		static Button MakeButton(Activity a, string text, Color face)
		{
			var b = new Button(a) { Text = text };
			b.SetTextColor(Color.Rgb(236, 238, 244));
			b.SetBackgroundColor(face);
			b.TextSize = 18;
			b.SetAllCaps(false);
			b.SetPadding(40, 28, 40, 28);
			return b;
		}

		/// <summary>Shows a full-screen report and blocks the calling (non-UI) thread until a button is tapped.</summary>
		static bool ShowDialog(string title, string savedTo, string report, bool offerContinue)
		{
			var activity = GetActivity();
			if (activity == null)
				return false;

			var done = new ManualResetEventSlim(false);
			var muteChosen = false;
			activity.RunOnUiThread(() =>
			{
				try
				{
					var dialog = new Dialog(activity, 0x01030007 /* android.R.style.Theme_Black_NoTitleBar_Fullscreen */);
					var root = new LinearLayout(activity) { Orientation = Orientation.Vertical };
					root.SetBackgroundColor(Color.Rgb(16, 18, 26));
					root.SetPadding(48, 32, 48, 24);

					var head = new TextView(activity) { Text = title, TextSize = 22 };
					head.SetTextColor(Color.Rgb(255, 190, 70));
					head.SetTypeface(Typeface.DefaultBold, TypefaceStyle.Bold);
					root.AddView(head);

					var sub = new TextView(activity)
					{
						Text = (savedTo != null ? "Saved to " + savedTo + ". " : "") + "Take a screenshot or send that file. Scroll for the full report.",
						TextSize = 14
					};
					sub.SetTextColor(Color.Rgb(170, 184, 206));
					sub.SetPadding(0, 8, 0, 16);
					root.AddView(sub);

					var scroll = new ScrollView(activity);
					var body = new TextView(activity) { Text = report, TextSize = 12 };
					body.SetTextColor(Color.Rgb(236, 238, 244));
					body.Typeface = Typeface.Monospace;
					body.SetBackgroundColor(Color.Rgb(28, 32, 44));
					body.SetPadding(24, 24, 24, 24);
					scroll.AddView(body);
					root.AddView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MatchParent, 0, 1f));

					var row = new LinearLayout(activity) { Orientation = Orientation.Horizontal };
					row.SetPadding(0, 20, 0, 0);
					var lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WrapContent, 1f) { LeftMargin = 12, RightMargin = 12 };

					var primary = MakeButton(activity, offerContinue ? "Continue" : "Close", Color.Rgb(60, 82, 120));
					primary.Click += (_, _) => { dialog.Dismiss(); done.Set(); };
					row.AddView(primary, lp);
					if (offerContinue)
					{
						var mute = MakeButton(activity, "Continue with sound off", Color.Rgb(120, 78, 20));
						mute.Click += (_, _) => { muteChosen = true; dialog.Dismiss(); done.Set(); };
						row.AddView(mute, lp);
					}

					root.AddView(row);
					dialog.SetContentView(root);
					dialog.SetCancelable(false);
					dialog.Show();
				}
				catch (Exception ex)
				{
					Console.WriteLine("[CrashReporter] dialog failed: " + ex);
					done.Set();
				}
			});

			done.Wait();
			return muteChosen;
		}
	}
}
