using System;
using Android.App;
using Android.Runtime;

namespace OpenRA.Android
{
	[Register("com.nathanr.openratouch.MainApplication")]
	[Application(
		Label = "OpenRA Touch",
		Icon = "@mipmap/app_icon",
		RoundIcon = "@mipmap/app_icon",
		AllowBackup = true,
		SupportsRtl = true,
		HasCode = true,
		ExtractNativeLibs = true,
		ResizeableActivity = true,
		RequestLegacyExternalStorage = true)]
	public class MainApplication : Application
	{
		public MainApplication(IntPtr handle, JniHandleOwnership transfer)
			: base(handle, transfer)
		{
		}

		static bool IsGameProcess()
		{
			try
			{
				var name = System.IO.File.ReadAllText("/proc/self/cmdline").Trim('\0', ' ', '\n');
				return name.EndsWith(":game", StringComparison.Ordinal);
			}
			catch
			{
				return true; // if unsure, behave like before
			}
		}

		public override void OnCreate()
		{
			base.OnCreate();

			// The picker runs in the main process; the game (SDLActivity) runs in the ':game' process.
			// Only the game process needs the native-method bridge.
			if (!IsGameProcess())
			{
				Console.WriteLine("[MainApplication] Main process (picker) - not registering game JNI.");
				return;
			}

			Console.WriteLine("[MainApplication] Application OnCreate - registering JNI methods...");
			try
			{
				AndroidGameBridge.RegisterJniMethods();
			}
			catch (Exception ex)
			{
				Console.WriteLine($"[MainApplication] Error registering JNI methods: {ex}");
			}
		}
	}
}
