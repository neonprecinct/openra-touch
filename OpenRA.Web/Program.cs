#region Copyright & License Information
/*
 * Copyright (c) The OpenRA Developers and Contributors
 * This file is part of OpenRA, which is free software. It is made
 * available to you under the terms of the GNU General Public License
 * as published by the Free Software Foundation, either version 3 of
 * the License, or (at your option) any later version. For more
 * information, see COPYING.
 */
#endregion

using System;
using System.Collections.Generic;
using System.Runtime.InteropServices.JavaScript;

namespace OpenRA.Web
{
	public static partial class Program
	{
		public static void Main(string[] args)
		{
			Console.WriteLine("[web] starting OpenRA (WebAssembly)");

			// Never true: keeps the signature stubs referenced so the trampolines are generated.
			if (Environment.GetEnvironmentVariable("NP_NEVER_SET_THIS") == "touch-gl-stubs")
				GLSignatureStubs.Touch();

			// main.js passes the canvas size ("W,H") and the game picked in the web game picker ("mod=<id>")
			var mod = "neonprecinct";
			var a = new List<string> { "Engine.EngineDir=/openra", "Engine.SupportDir=/support" };
			foreach (var arg in args)
			{
				if (arg.StartsWith("mod=", StringComparison.Ordinal))
					mod = arg[4..];
				else if (arg.StartsWith("rs=", StringComparison.Ordinal))
					Platform.BrowserInputScale = float.Parse(arg[3..], System.Globalization.CultureInfo.InvariantCulture);
				else if (arg.Contains(','))
				{
					a.Add("Graphics.Mode=Windowed");
					a.Add("Graphics.WindowedSize=" + arg);
				}
			}

			a.Add("Game.Mod=" + mod);

			try
			{
				OpenRA.Support.HttpClientFactory.BrowserProxyBase = ProxyBase();
				OpenRA.Support.HttpClientFactory.BrowserSyncFs = SyncFs;
			}
			catch (Exception e)
			{
				Console.WriteLine("[web] no download proxy: " + e.Message);
			}

			try
			{
				Game.InitializeAndRun(a.ToArray());
				Console.WriteLine("[web] initialized");
			}
			catch (Exception e)
			{
				Console.WriteLine("[web] init failed: " + e);
				throw;
			}
		}

		[JSImport("globalThis.npSyncFs")]
		internal static partial void SyncFs();

		[JSImport("globalThis.npProxyBase")]
		internal static partial string ProxyBase();

		[JSExport]
		public static bool Frame()
		{
			try
			{
				return Game.BrowserFrame();
			}
			catch (Exception e)
			{
				Console.WriteLine("[web] frame exception: " + e);
				throw;
			}
		}
	}
}
