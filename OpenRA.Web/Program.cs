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

			var a = new List<string> { "Engine.EngineDir=/openra", "Engine.SupportDir=/support", "Game.Mod=neonprecinct" };

			// main.js passes the canvas size so the game renders at the page's resolution
			if (args.Length > 0 && args[0].Contains(','))
			{
				a.Add("Graphics.Mode=Windowed");
				a.Add("Graphics.WindowedSize=" + args[0]);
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
