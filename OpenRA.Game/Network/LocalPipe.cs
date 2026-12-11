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

using System.Collections.Generic;

namespace OpenRA.Network
{
	/// <summary>
	/// In-memory replacement for the loopback TCP socket between the client and the local
	/// (skirmish) server. Used by single-threaded browser (WebAssembly) builds, where neither
	/// threads nor sockets are available. Both ends are pumped from the main game loop.
	/// </summary>
	public sealed class LocalPipe
	{
		public readonly Queue<byte[]> ToServer = new();
		public readonly Queue<byte[]> ToClient = new();
		public bool ClientClosed;
		public bool ServerClosed;
	}
}
