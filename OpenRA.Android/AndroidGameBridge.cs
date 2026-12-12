using System;
using System.IO;
using System.Linq;
using Java.Interop;
using OpenRA.Platforms.Default;

namespace OpenRA.Android
{
	public static class AndroidGameBridge
	{
		public static void RegisterJniMethods()
		{
			try
			{
				Console.WriteLine("[AndroidGameBridge] Registering JNI methods for org.libsdl.app.SDLActivity...");
				var sdlClass = JniEnvironment.Types.FindClass("org/libsdl/app/SDLActivity");
				var methods = new[]
				{
					new JniNativeMethodRegistration(
						"runManagedGame",
						"()V",
						(Action<IntPtr, IntPtr>)RunManagedGame),
					new JniNativeMethodRegistration(
						"nativeOnTouchEvent",
						"(IIII)V",
						(Action<IntPtr, IntPtr, int, int, int, int>)OnNativeTouchEvent)
				};
				JniEnvironment.Types.RegisterNatives(sdlClass, methods, methods.Length);
				Console.WriteLine("[AndroidGameBridge] Successfully registered JNI methods for SDLActivity!");
			}
			catch (Exception ex)
			{
				Console.WriteLine($"[AndroidGameBridge] Error registering JNI methods: {ex}");
			}
		}

		static void OnNativeTouchEvent(IntPtr env, IntPtr clazz, int action, int pointerId, int x, int y)
		{
			// No-op: touch events are already natively delivered to the SDL event queue via SDLSurface
		}

		public static void ApplyImmersiveFullscreen()
		{
			try
			{
				Console.WriteLine("[AndroidGameBridge] Applying immersive sticky fullscreen mode...");
				var classRef = global::Android.Runtime.JNIEnv.FindClass("org/libsdl/app/SDLActivity");
				if (classRef != IntPtr.Zero)
				{
					var getContextMethod = global::Android.Runtime.JNIEnv.GetStaticMethodID(classRef, "getContext", "()Landroid/content/Context;");
					if (getContextMethod != IntPtr.Zero)
					{
						var activityPtr = global::Android.Runtime.JNIEnv.CallStaticObjectMethod(classRef, getContextMethod);
						if (activityPtr != IntPtr.Zero)
						{
							var activity = Java.Lang.Object.GetObject<global::Android.App.Activity>(activityPtr, global::Android.Runtime.JniHandleOwnership.DoNotTransfer);
							activity?.RunOnUiThread(() =>
							{
								try
								{
									var window = activity.Window;
									if (window != null)
									{
										window.AddFlags(global::Android.Views.WindowManagerFlags.Fullscreen | global::Android.Views.WindowManagerFlags.KeepScreenOn);
										window.ClearFlags(global::Android.Views.WindowManagerFlags.ForceNotFullscreen);

										if (global::Android.OS.Build.VERSION.SdkInt >= global::Android.OS.BuildVersionCodes.R)
										{
											window.SetDecorFitsSystemWindows(false);
											var controller = window.InsetsController;
											if (controller != null)
											{
												controller.Hide(global::Android.Views.WindowInsets.Type.SystemBars());
												controller.SystemBarsBehavior = (int)global::Android.Views.WindowInsetsControllerBehavior.ShowTransientBarsBySwipe;
											}
										}
										else
										{
											var flags = global::Android.Views.SystemUiFlags.ImmersiveSticky
												| global::Android.Views.SystemUiFlags.Fullscreen
												| global::Android.Views.SystemUiFlags.HideNavigation
												| global::Android.Views.SystemUiFlags.LayoutStable
												| global::Android.Views.SystemUiFlags.LayoutFullscreen
												| global::Android.Views.SystemUiFlags.LayoutHideNavigation;
											window.DecorView.SystemUiVisibility = (global::Android.Views.StatusBarVisibility)flags;
										}
									}
								}
								catch (Exception ex)
								{
									Console.WriteLine($"[AndroidGameBridge] Failed to configure window insets: {ex.Message}");
								}
							});
						}
					}

					var setWindowStyle = global::Android.Runtime.JNIEnv.GetStaticMethodID(classRef, "setWindowStyle", "(Z)V");
					if (setWindowStyle != IntPtr.Zero)
						global::Android.Runtime.JNIEnv.CallStaticVoidMethod(classRef, setWindowStyle, new global::Android.Runtime.JValue(true));
				}
			}
			catch (Exception ex)
			{
				Console.WriteLine($"[AndroidGameBridge] ApplyImmersiveFullscreen error: {ex.Message}");
			}
		}

		static global::Android.App.Activity GetSdlActivity()
		{
			var classRef = global::Android.Runtime.JNIEnv.FindClass("org/libsdl/app/SDLActivity");
			if (classRef == IntPtr.Zero)
				return null;
			var getContextMethod = global::Android.Runtime.JNIEnv.GetStaticMethodID(classRef, "getContext", "()Landroid/content/Context;");
			if (getContextMethod == IntPtr.Zero)
				return null;
			var ptr = global::Android.Runtime.JNIEnv.CallStaticObjectMethod(classRef, getContextMethod);
			return ptr == IntPtr.Zero ? null : Java.Lang.Object.GetObject<global::Android.App.Activity>(ptr, global::Android.Runtime.JniHandleOwnership.TransferLocalRef);
		}

		/// <summary>Start the picker (main process) and end this game process. Called by the in-game GAMES / quit buttons.</summary>
		static void ReturnToPicker()
		{
			try
			{
				try { Game.Settings.Save(); } catch { }
				var ctx = global::Android.App.Application.Context;
				var intent = new global::Android.Content.Intent();
				intent.SetClassName(ctx, "com.nathanr.openratouch.PickerActivity");
				intent.AddFlags(global::Android.Content.ActivityFlags.NewTask | global::Android.Content.ActivityFlags.ClearTop | global::Android.Content.ActivityFlags.ClearTask);
				ctx.StartActivity(intent);
			}
			catch (Exception ex)
			{
				Console.WriteLine($"[OpenRA.Android] ReturnToPicker failed to start the picker: {ex}");
				return; // stay in the game rather than kill it with nowhere to go
			}

			// Give the picker a moment to come up, then end the game process so the next start is clean.
			var killer = new System.Threading.Thread(() =>
			{
				System.Threading.Thread.Sleep(450);
				global::Android.OS.Process.KillProcess(global::Android.OS.Process.MyPid());
			})
			{ IsBackground = true };
			killer.Start();
		}

		public static void RunManagedGame(IntPtr env, IntPtr clazz)
		{
			Console.WriteLine("[AndroidGameBridge] runManagedGame called from SDLThread!");
			try
			{
				ApplyImmersiveFullscreen();
				Game.OnShellmapLoaded += ApplyImmersiveFullscreen;

				var context = global::Android.App.Application.Context;
				CrashReporter.Install(context);
				NativeLibraryResolver.Initialize();

				string baseDir = null;
				try
				{
					var ext = context.GetExternalFilesDir(null)?.AbsolutePath;
					if (!string.IsNullOrEmpty(ext))
					{
						var testDir = Path.Combine(ext, "Game");
						Directory.CreateDirectory(testDir);
						baseDir = ext;
					}
				}
				catch (Exception ex)
				{
					Console.WriteLine($"[AndroidGameBridge] Failed to use external files dir, falling back to internal: {ex.Message}");
				}

				if (string.IsNullOrEmpty(baseDir))
					baseDir = context.FilesDir.AbsolutePath;

				var gameDir = Path.Combine(baseDir, "Game");
				var supportDir = Path.Combine(baseDir, "Support");

				Directory.CreateDirectory(gameDir);
				Directory.CreateDirectory(supportDir);

				Platform.OverrideEngineDir(gameDir);
				Platform.OverrideSupportDir(supportDir);
				CrashReporter.SetSupportDir(supportDir);

				try
				{
					AssetExtractor.EnsureAssetsExtracted(context, gameDir, msg => Console.WriteLine($"[OpenRA.Android] {msg}"));
					AssetExtractor.EnsureContentExtracted(context, supportDir, msg => Console.WriteLine($"[OpenRA.Android] {msg}"));
				}
				catch (Exception ex)
				{
					Console.WriteLine($"[OpenRA.Android] Extraction failed in {gameDir}: {ex.Message}");
					if (baseDir != context.FilesDir.AbsolutePath)
					{
						Console.WriteLine("[OpenRA.Android] Retrying asset extraction in internal FilesDir...");
						baseDir = context.FilesDir.AbsolutePath;
						gameDir = Path.Combine(baseDir, "Game");
						supportDir = Path.Combine(baseDir, "Support");
						Directory.CreateDirectory(gameDir);
						Directory.CreateDirectory(supportDir);
						Platform.OverrideEngineDir(gameDir);
						Platform.OverrideSupportDir(supportDir);
						CrashReporter.SetSupportDir(supportDir);
						AssetExtractor.EnsureAssetsExtracted(context, gameDir, msg => Console.WriteLine($"[OpenRA.Android] {msg}"));
						AssetExtractor.EnsureContentExtracted(context, supportDir, msg => Console.WriteLine($"[OpenRA.Android] {msg}"));
					}
					else
					{
						throw;
					}
				}

				// Pre-load mod and platform assemblies packaged in the APK into the default load context
				var modAssemblies = new[] { "OpenRA.Platforms.Default", "OpenRA.Mods.Common", "OpenRA.Mods.Cnc", "OpenRA.Mods.D2k" };
				foreach (var modAsm in modAssemblies)
				{
					try
					{
						var loaded = System.Reflection.Assembly.Load(new System.Reflection.AssemblyName(modAsm));
						Console.WriteLine($"[OpenRA.Android] Pre-loaded assembly: {loaded.FullName}");
					}
					catch (Exception ex)
					{
						Console.WriteLine($"[OpenRA.Android] Failed to pre-load assembly {modAsm}: {ex.Message}");
					}
				}

				var activeMod = "ra";
				string requestedMod = null;
				try
				{
					var sdlActivity = GetSdlActivity();
					requestedMod = sdlActivity?.Intent?.GetStringExtra("openra_mod");
				}
				catch (Exception ex)
				{
					Console.WriteLine($"[OpenRA.Android] Could not read requested mod: {ex.Message}");
				}

				var settingsFile = Path.Combine(supportDir, "settings.yaml");
				if (File.Exists(settingsFile))
				{
					try
					{
						var yaml = MiniYaml.FromFile(settingsFile);
						foreach (var node in yaml)
						{
							if (node.Key == "Game")
							{
								foreach (var sub in node.Value.Nodes)
								{
									if (sub.Key == "LastActiveMod" && !string.IsNullOrWhiteSpace(sub.Value?.Value))
									{
										activeMod = sub.Value.Value.Trim();
										break;
									}
								}

								break;
							}
						}
					}
					catch (Exception ex)
					{
						Console.WriteLine($"[OpenRA.Android] Failed reading LastActiveMod from settings: {ex.Message}");
					}
				}

				// The game picker passes the chosen mod (ra, cnc, d2k or <id>-content) in the launch intent.
				if (!string.IsNullOrWhiteSpace(requestedMod) && requestedMod.All(c => char.IsLetterOrDigit(c) || c == '-' || c == '_'))
					activeMod = requestedMod;

				Game.AndroidReturnToPicker = ReturnToPicker;
				Console.WriteLine($"[OpenRA.Android] Starting with active mod: {activeMod} (requested: {requestedMod ?? "none"})");

				// OpenRA Touch: show the report from a previous crash (if any) before starting.
				var soundOff = CrashReporter.ShowPendingIfAny();

				var args = new[]
				{
					"Game.Mod=" + activeMod,
					"Graphics.GLProfile=Embedded",
					"Graphics.Mode=Fullscreen",
					"Graphics.CapFramerate=True",
					"Graphics.MaxFramerate=60",
					"Game.MouseControlStyle=Classic",
					"Game.MouseScroll=Standard",
					"Game.ViewportEdgeScroll=False",
					"Game.UseAlternateScrollButton=False",
					"Game.IntroductionPromptVersion=2"
				};

				if (soundOff)
					args = [.. args, "Sound.Mute=True"];

				Game.InitializeAndRun(args);
			}
			catch (Exception ex)
			{
				Console.WriteLine($"[OpenRA.Android] Critical game error in RunManagedGame: {ex}");
				try
				{
					OpenRA.Log.Write("exception", $"Unhandled exception on Android: {ex}");
				}
				catch
				{
				}

				try
				{
					CrashReporter.ReportAndShow(ex);
				}
				catch (Exception reportEx)
				{
					Console.WriteLine($"[OpenRA.Android] Crash reporter failed: {reportEx}");
				}
			}
			finally
			{
				OpenRA.TouchInputAdapter.Instance.Reset();
				OpenRA.Game.CloseServer();
			}
		}
	}
}
