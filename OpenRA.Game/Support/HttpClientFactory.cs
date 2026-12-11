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
using System.Net.Http;

namespace OpenRA.Support
{
	public static class HttpClientFactory
	{
		const int MaxConnectionPerServer = 20;
		static readonly TimeSpan ConnectionLifeTime = TimeSpan.FromMinutes(1);

		static readonly Lazy<HttpMessageHandler> Handler = new(GetHandler);

		/// <summary>
		/// Browser (WebAssembly) builds: cross-origin requests are routed through the CORS proxy in serve.py
		/// ("<origin>/proxy?url="). Set by OpenRA.Web at startup.
		/// </summary>
		public static string BrowserProxyBase;

		/// <summary>Browser builds: flush the IndexedDB-backed support dir (set by the web host).</summary>
		public static Action BrowserSyncFs;

		/// <summary>Browser builds: origin of the page (serve.py), or null.</summary>
		public static string BrowserServerBase
		{
			get
			{
				var i = BrowserProxyBase?.IndexOf("/proxy", StringComparison.Ordinal) ?? -1;
				return i < 0 ? null : BrowserProxyBase[..i];
			}
		}

		public static HttpClient Create()
		{
			return new HttpClient(Handler.Value, false);
		}

		sealed class BrowserProxyHandler : DelegatingHandler
		{
			public BrowserProxyHandler()
				: base(new HttpClientHandler()) { }

			protected override System.Threading.Tasks.Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, System.Threading.CancellationToken cancellationToken)
			{
				var uri = request.RequestUri;
				if (BrowserProxyBase != null && uri != null && uri.IsAbsoluteUri && !BrowserProxyBase.StartsWith(uri.GetLeftPart(UriPartial.Authority) + "/", StringComparison.OrdinalIgnoreCase))
					request.RequestUri = new Uri(BrowserProxyBase + Uri.EscapeDataString(uri.AbsoluteUri));

				request.Options.Set(new HttpRequestOptionsKey<bool>("WebAssemblyEnableStreamingResponse"), false);
				return base.SendAsync(request, cancellationToken);
			}
		}

		static HttpMessageHandler GetHandler()
		{
			if (OperatingSystem.IsBrowser())
				return new BrowserProxyHandler();

			return new SocketsHttpHandler
			{
				// https://github.com/dotnet/corefx/issues/26895
				// https://github.com/dotnet/corefx/issues/26331
				// https://github.com/dotnet/corefx/pull/26839
				PooledConnectionLifetime = ConnectionLifeTime,
				PooledConnectionIdleTimeout = ConnectionLifeTime,
				MaxConnectionsPerServer = MaxConnectionPerServer
			};
		}
	}
}
