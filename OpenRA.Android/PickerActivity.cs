using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Android.App;
using Android.Content;
using Android.Content.PM;
using Android.Graphics;
using Android.Graphics.Drawables;
using Android.OS;
using Android.Views;
using Android.Widget;

namespace OpenRA.Android
{
	/// <summary>
	/// OpenRA Touch start screen: pick a game or open the content downloader.
	/// Runs in the app's main process. The game itself (SDLActivity) runs in the ":game" process, so
	/// "back to games" can simply end that process and land here again.
	/// </summary>
	[Activity(
		Name = "com.nathanr.openratouch.PickerActivity",
		Label = "OpenRA Touch",
		Icon = "@mipmap/app_icon",
		RoundIcon = "@mipmap/app_icon",
		MainLauncher = true,
		Exported = true,
		LaunchMode = LaunchMode.SingleTask,
		ConfigurationChanges = ConfigChanges.Orientation | ConfigChanges.ScreenSize | ConfigChanges.ScreenLayout | ConfigChanges.SmallestScreenSize | ConfigChanges.UiMode | ConfigChanges.KeyboardHidden,
		ScreenOrientation = ScreenOrientation.SensorLandscape,
		Theme = "@android:style/Theme.NoTitleBar.Fullscreen")]
	public class PickerActivity : Activity
	{
		public const string ExtraMod = "openra_mod";

		sealed class Game
		{
			public string Id, Title, Tagline;
			public Color Accent;
			public bool BuiltIn; // original content shipped inside the APK: always installed, nothing to download
		}

		static readonly Game[] Games =
		[
			new() { Id = "ra", Title = "Red Alert", Tagline = "Allies vs Soviets", Accent = Color.Rgb(196, 64, 48) },
			new() { Id = "cnc", Title = "Tiberian Dawn", Tagline = "GDI vs Nod", Accent = Color.Rgb(222, 168, 44) },
			new() { Id = "d2k", Title = "Dune 2000", Tagline = "Atreides, Harkonnen, Ordos", Accent = Color.Rgb(204, 112, 48) },
			new() { Id = "neonprecinct", Title = "Neon Precinct", Tagline = "Metro Police vs The Hackers", Accent = Color.Rgb(255, 47, 208), BuiltIn = true },
		];

		// Charcoal / steel blue / amber. No green.
		static readonly Color Bg = Color.Rgb(16, 18, 26);
		static readonly Color Card = Color.Rgb(30, 35, 50);
		static readonly Color Steel = Color.Rgb(96, 116, 148);
		static readonly Color Amber = Color.Rgb(255, 190, 70);
		static readonly Color Text = Color.Rgb(236, 238, 244);
		static readonly Color Dim = Color.Rgb(170, 184, 206);

		readonly Dictionary<string, string[]> testFiles = [];
		bool contentMode;
		FrameLayout host;

		protected override void OnCreate(Bundle savedInstanceState)
		{
			base.OnCreate(savedInstanceState);
			LoadTestFiles();
			host = new FrameLayout(this);
			host.SetBackgroundColor(Bg);
			SetContentView(host);
			Render();
		}

		protected override void OnResume()
		{
			base.OnResume();
			HideSystemBars();
			Render(); // content may have been installed while we were away
		}

		public override void OnWindowFocusChanged(bool hasFocus)
		{
			base.OnWindowFocusChanged(hasFocus);
			if (hasFocus)
				HideSystemBars();
		}

		void HideSystemBars()
		{
			try
			{
				if ((int)Build.VERSION.SdkInt >= 30)
				{
					Window.SetDecorFitsSystemWindows(false);
					var c = Window.InsetsController;
					if (c != null)
					{
						c.Hide(WindowInsets.Type.SystemBars());
						c.SystemBarsBehavior = (int)WindowInsetsControllerBehavior.ShowTransientBarsBySwipe;
					}
				}
			}
			catch { }
		}

		public override void OnBackPressed()
		{
			if (contentMode)
			{
				contentMode = false;
				Render();
				return;
			}

			base.OnBackPressed();
		}

		// ---------- content detection ----------
		void LoadTestFiles()
		{
			try
			{
				using var s = Assets.Open("content-tests.txt");
				using var r = new StreamReader(s);
				string line;
				while ((line = r.ReadLine()) != null)
				{
					var tab = line.IndexOf('\t');
					if (tab > 0)
						testFiles[line[..tab]] = line[(tab + 1)..].Split(';', StringSplitOptions.RemoveEmptyEntries);
				}
			}
			catch (Exception ex) { Console.WriteLine("[Picker] content-tests.txt: " + ex.Message); }
		}

		IEnumerable<string> SupportDirs()
		{
			var ext = GetExternalFilesDir(null)?.AbsolutePath;
			if (!string.IsNullOrEmpty(ext))
				yield return System.IO.Path.Combine(ext, "Support");
			yield return System.IO.Path.Combine(FilesDir.AbsolutePath, "Support");
		}

		bool IsInstalled(string modId)
		{
			if (Games.Any(g => g.Id == modId && g.BuiltIn))
				return true;

			if (!testFiles.TryGetValue(modId, out var files) || files.Length == 0)
				return true; // unknown: let the engine decide

			foreach (var dir in SupportDirs())
				if (files.All(f => File.Exists(System.IO.Path.Combine(dir, f)) || Directory.Exists(System.IO.Path.Combine(dir, f))))
					return true;

			return false;
		}

		// ---------- launching ----------
		void Launch(string modId)
		{
			try
			{
				var intent = new Intent();
				intent.SetClassName(this, "org.libsdl.app.SDLActivity");
				intent.PutExtra(ExtraMod, modId);
				intent.AddFlags(ActivityFlags.ClearTop);
				StartActivity(intent);
			}
			catch (Exception ex)
			{
				Toast.MakeText(this, "Could not start the game: " + ex.Message, ToastLength.Long).Show();
			}
		}

		// ---------- UI ----------
		int Dp(float v) => (int)(v * Resources.DisplayMetrics.Density + 0.5f);

		static GradientDrawable Box(Color fill, Color stroke, int strokePx, int radiusPx)
		{
			var g = new GradientDrawable();
			g.SetColor(fill);
			g.SetStroke(strokePx, stroke);
			g.SetCornerRadius(radiusPx);
			return g;
		}

		TextView Label(string text, float sp, Color color, bool bold = false, GravityFlags gravity = GravityFlags.Center)
		{
			var t = new TextView(this) { Text = text, TextSize = sp, Gravity = gravity };
			t.SetTextColor(color);
			if (bold)
				t.SetTypeface(Typeface.DefaultBold, TypefaceStyle.Bold);
			return t;
		}

		void Pressable(View v, Action onTap)
		{
			v.Clickable = true;
			v.LongClickable = false;
			v.HapticFeedbackEnabled = false;
			v.Touch += (_, e) =>
			{
				if (e.Event.Action == MotionEventActions.Down)
					v.Alpha = 0.7f;
				else if (e.Event.Action is MotionEventActions.Up or MotionEventActions.Cancel)
					v.Alpha = 1f;
				e.Handled = false;
			};
			v.Click += (_, _) => onTap();
		}

		View GameCard(Game g)
		{
			var installed = IsInstalled(g.Id);
			var card = new LinearLayout(this) { Orientation = Orientation.Vertical };
			card.SetGravity(GravityFlags.Center);
			card.Background = Box(Card, installed ? Steel : Amber, Dp(2), Dp(18));
			card.SetPadding(Dp(14), Dp(14), Dp(14), Dp(14));

			var stripe = new View(this);
			stripe.SetBackgroundColor(g.Accent);
			card.AddView(stripe, new LinearLayout.LayoutParams(Dp(96), Dp(8)) { BottomMargin = Dp(18), Gravity = GravityFlags.CenterHorizontal });

			card.AddView(Label(g.Title, 26, Text, true));
			var tag = Label(g.Tagline, 15, Dim);
			tag.SetPadding(0, Dp(6), 0, Dp(20));
			card.AddView(tag);

			string status;
			Color statusColor;
			if (g.BuiltIn)
			{
				status = contentMode ? "Built in. Nothing to download.\nTap to play" : "Tap to play";
				statusColor = Text;
			}
			else if (contentMode)
			{
				status = installed ? "Content installed.\nTap to manage or add more." : "Content missing.\nTap to download it.";
				statusColor = installed ? Dim : Amber;
			}
			else
			{
				status = installed ? "Tap to play" : "Content not installed.\nTap to open the downloader.";
				statusColor = installed ? Text : Amber;
			}

			var st = Label(status, 17, statusColor, true);
			st.SetPadding(Dp(8), Dp(10), Dp(8), Dp(10));
			st.Background = Box(installed ? Color.Rgb(48, 62, 92) : Color.Rgb(86, 58, 14), Color.Transparent, 0, Dp(12));
			card.AddView(st);

			Pressable(card, () => Launch(contentMode && !g.BuiltIn ? g.Id + "-content" : g.Id));
			return card;
		}

		void Render()
		{
			host.RemoveAllViews();
			var root = new LinearLayout(this) { Orientation = Orientation.Vertical };
			root.SetPadding(Dp(36), Dp(20), Dp(36), Dp(20));

			root.AddView(Label("OpenRA Touch", 34, Amber, true));
			var sub = Label(contentMode ? "Download or manage game content" : "Choose a game", 18, Dim);
			sub.SetPadding(0, Dp(2), 0, Dp(14));
			root.AddView(sub);

			var row = new LinearLayout(this) { Orientation = Orientation.Horizontal };
			foreach (var g in Games)
				row.AddView(GameCard(g), new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MatchParent, 1f) { LeftMargin = Dp(8), RightMargin = Dp(8) });
			root.AddView(row, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MatchParent, 0, 1f));

			var bottom = new LinearLayout(this) { Orientation = Orientation.Horizontal };
			bottom.SetGravity(GravityFlags.CenterVertical);
			bottom.SetPadding(Dp(8), Dp(14), Dp(8), 0);

			var main = Label(contentMode ? "Back to games" : "Content downloader / installer", 20, Text, true);
			main.SetPadding(Dp(24), Dp(18), Dp(24), Dp(18));
			main.Background = Box(Color.Rgb(48, 62, 92), Steel, Dp(2), Dp(14));
			Pressable(main, () => { contentMode = !contentMode; Render(); });
			bottom.AddView(main, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WrapContent, 1f));

			var ver = Label("v" + PackageManager.GetPackageInfo(PackageName, 0).VersionName + "\nOpenRA is free software (GPLv3).\nNo EA game files are included. Neon Precinct is original and built in.", 12, Dim, false, GravityFlags.Right);
			bottom.AddView(ver, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WrapContent, 1f) { LeftMargin = Dp(16) });
			root.AddView(bottom);

			host.AddView(root, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MatchParent, ViewGroup.LayoutParams.MatchParent));
		}
	}
}
