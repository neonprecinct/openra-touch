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
using System.IO;
using System.Net;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using OpenRA.FileSystem;
using OpenRA.Primitives;
using OpenRA.Support;
using OpenRA.Widgets;

namespace OpenRA.Mods.Common.Widgets.Logic
{
	public class DownloadPackageLogic : ChromeLogic
	{
		[FluentReference("title")]
		const string Downloading = "label-downloading";

		[FluentReference]
		const string FetchingMirrorList = "label-fetching-mirror-list";

		[FluentReference]
		const string UnknownHost = "label-unknown-host";

		[FluentReference]
		const string DownloadFailed = "label-download-failed";

		[FluentReference("host", "received", "suffix")]
		const string DownloadingFrom = "label-downloading-from";

		[FluentReference("host", "received", "total", "suffix", "progress")]
		const string DownloadingFromProgress = "label-downloading-from-progress";

		[FluentReference]
		const string VerifyingArchive = "label-verifying-archive";

		[FluentReference]
		const string ArchiveValidationFailed = "label-archive-validation-failed";

		[FluentReference]
		const string Extracting = "label-extracting-archive";

		[FluentReference("entry")]
		const string ExtractingEntry = "label-extracting-archive-entry";

		[FluentReference]
		const string ArchiveExtractionFailed = "label-archive-extraction-failed";

		[FluentReference]
		const string MirrorSelectionFailed = "label-mirror-selection-failed";

		static readonly string[] SizeSuffixes = ["bytes", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB"];

		readonly ModData modData;
		readonly ModContent.ModDownload download;
		readonly Action onSuccess;

		readonly Widget panel;
		readonly ProgressBarWidget progressBar;

		Func<string> getStatusText = () => "";
		string downloadHost;

		[ObjectCreator.UseCtor]
		public DownloadPackageLogic(Widget widget, ModData modData, ModContent.ModDownload download, Action onSuccess)
		{
			this.modData = modData;
			this.download = download;
			this.onSuccess = onSuccess;

			Log.AddChannel("install", "install.log");

			panel = widget.Get("PACKAGE_DOWNLOAD_PANEL");
			progressBar = panel.Get<ProgressBarWidget>("PROGRESS_BAR");

			var statusLabel = panel.Get<LabelWidget>("STATUS_LABEL");
			var statusFont = Game.Renderer.Fonts[statusLabel.Font];
			var status = new CachedTransform<string, string>(s => WidgetUtils.TruncateText(s, statusLabel.Bounds.Width, statusFont));
			statusLabel.GetText = () => status.Update(getStatusText());

			var text = FluentProvider.GetMessage(Downloading, "title", download.Title);
			panel.Get<LabelWidget>("TITLE").GetText = () => text;

			ShowDownloadDialog();
		}

		void ShowDownloadDialog()
		{
			getStatusText = () => FluentProvider.GetMessage(FetchingMirrorList);
			progressBar.Indeterminate = true;

			var retryButton = panel.Get<ButtonWidget>("RETRY_BUTTON");
			retryButton.IsVisible = () => false;

			var cancelButton = panel.Get<ButtonWidget>("CANCEL_BUTTON");

			void OnDownloadProgress(long total, long read, int progressPercentage)
			{
				var dataReceived = 0.0f;
				var dataTotal = 0.0f;
				var mag = 0;
				var dataSuffix = "";
				var host = downloadHost ?? FluentProvider.GetMessage(UnknownHost);

				if (total < 0)
				{
					mag = (int)Math.Log(read, 1024);
					dataReceived = read / (float)(1L << (mag * 10));
					dataSuffix = SizeSuffixes[mag];

					getStatusText = () => FluentProvider.GetMessage(DownloadingFrom,
						"host", host,
						"received", $"{dataReceived:0.00}",
						"suffix", dataSuffix);
					progressBar.Indeterminate = true;
				}
				else
				{
					mag = (int)Math.Log(total, 1024);
					dataTotal = total / (float)(1L << (mag * 10));
					dataReceived = read / (float)(1L << (mag * 10));
					dataSuffix = SizeSuffixes[mag];

					getStatusText = () => FluentProvider.GetMessage(DownloadingFromProgress,
						"host", host,
						"received", $"{dataReceived:0.00}",
						"total", $"{dataTotal:0.00}",
						"suffix", dataSuffix,
						"progress", progressPercentage);
					progressBar.Indeterminate = false;
				}

				progressBar.Percentage = progressPercentage;
			}

			void OnExtractProgress(string s) => Game.RunAfterTick(() => getStatusText = () => s);

			void OnError(string s) => Game.RunAfterTick(() =>
			{
				var host = downloadHost ?? FluentProvider.GetMessage(UnknownHost);
				Log.Write("install", $"Download from {host} failed: " + s);

				progressBar.Indeterminate = false;
				progressBar.Percentage = 100;
				getStatusText = () => $"{host}: Error: {s}";
				retryButton.IsVisible = () => true;
				cancelButton.OnClick = Ui.CloseWindow;
			});

			void DownloadUrl(string url)
			{
				Log.Write("install", "Downloading " + url);

				var tokenSource = new CancellationTokenSource();
				var token = tokenSource.Token;
				downloadHost = new Uri(url).Host;

				cancelButton.OnClick = () =>
				{
					tokenSource.Cancel();
					Game.RunAfterTick(Ui.CloseWindow);
				};

				retryButton.OnClick = ShowDownloadDialog;

				Task.Run(async () =>
				{
					var file = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());

					try
					{
						var client = HttpClientFactory.Create();

						var response = await client.GetAsync(url, HttpCompletionOption.ResponseHeadersRead, token);

						if (response.StatusCode != HttpStatusCode.OK)
						{
							OnError(FluentProvider.GetMessage(DownloadFailed));
							return;
						}

						await using (var fileStream = new FileStream(file, FileMode.Create, FileAccess.Write, FileShare.ReadWrite, 8192, true))
						{
							await response.ReadAsStreamWithProgress(fileStream, OnDownloadProgress, token);
						}

						// Validate integrity
						if (!string.IsNullOrEmpty(download.SHA1))
						{
							getStatusText = () => FluentProvider.GetMessage(VerifyingArchive);
							progressBar.Indeterminate = true;

							var archiveValid = false;
							try
							{
								await using (var stream = File.OpenRead(file))
								{
									var archiveSHA1 = CryptoUtil.SHA1Hash(stream);
									Log.Write("install", "Downloaded SHA1: " + archiveSHA1);
									Log.Write("install", "Expected SHA1: " + download.SHA1);

									archiveValid = archiveSHA1 == download.SHA1;
								}
							}
							catch (Exception e)
							{
								Log.Write("install", "SHA1 calculation failed: " + e.ToString());
							}

							if (!archiveValid)
							{
								OnError(FluentProvider.GetMessage(ArchiveValidationFailed));
								return;
							}
						}

						// Automatically extract
						getStatusText = () => FluentProvider.GetMessage(Extracting);
						progressBar.Indeterminate = true;

						var extracted = new List<string>();
						try
						{
							await using (var stream = File.OpenRead(file))
							{
								var packageLoader = modData.ObjectCreator.CreateObject<IPackageLoader>($"{download.Type}Loader");

								if (packageLoader.TryParsePackage(stream, file, modData.ModFiles, out var package))
								{
									foreach (var kv in download.Extract)
									{
										if (!package.Contains(kv.Value))
										{
											Log.Write("install", $"Downloaded package does not contain {kv.Value} - skipping.");
											continue;
										}

										OnExtractProgress(FluentProvider.GetMessage(ExtractingEntry, "entry", kv.Value));
										Log.Write("install", "Extracting " + kv.Value);
										var targetPath = Platform.ResolvePath(kv.Key);
										Directory.CreateDirectory(Path.GetDirectoryName(targetPath));
										extracted.Add(targetPath);

										await using (var zz = package.GetStream(kv.Value))
										await using (var f = File.Create(targetPath))
											await zz.CopyToAsync(f);
									}

									package.Dispose();
								}
							}

							OpenRA.Support.HttpClientFactory.BrowserSyncFs?.Invoke();

							Game.RunAfterTick(() =>
							{
								Ui.CloseWindow();
								onSuccess();
							});
						}
						catch (Exception e)
						{
							Log.Write("install", "Archive extraction failed: " + e.ToString());

							foreach (var f in extracted)
							{
								Log.Write("install", "Deleting " + f);
								File.Delete(f);
							}

							OnError(FluentProvider.GetMessage(ArchiveExtractionFailed));
						}
					}
					catch (Exception e)
					{
						OnError(e.ToString());
					}
					finally
					{
						File.Delete(file);
					}
				}, token);
			}

			void StartInBrowser()
			{
			if (download.MirrorList != null)
			{
				Log.Write("install", "Fetching mirrors from " + download.MirrorList);

				Task.Run(async () =>
				{
					try
					{
						var client = HttpClientFactory.Create();
						var httpResponseMessage = await client.GetAsync(download.MirrorList);
						var result = await httpResponseMessage.Content.ReadAsStringAsync();

						var mirrorList = result.Split('\n', StringSplitOptions.RemoveEmptyEntries);
						DownloadUrl(mirrorList.Random(new MersenneTwister()));
					}
					catch (Exception e)
					{
						Log.Write("install", "Mirror selection failed with error:");
						Log.Write("install", e.ToString());
						OnError(FluentProvider.GetMessage(MirrorSelectionFailed));
					}
				});
			}
			else
				DownloadUrl(download.URL);
			}

			// Browser build served by serve.py: let the server download and unpack natively, then copy the files in
			if (OperatingSystem.IsBrowser() && HttpClientFactory.BrowserServerBase != null)
			{
				var tokenSource = new CancellationTokenSource();
				cancelButton.OnClick = () =>
				{
					tokenSource.Cancel();
					Game.RunAfterTick(Ui.CloseWindow);
				};

				retryButton.OnClick = ShowDownloadDialog;
				Task.Run(() => InstallViaServer(OnDownloadProgress, OnExtractProgress, OnError, StartInBrowser, tokenSource.Token));
			}
			else
				StartInBrowser();
		}

		async Task InstallViaServer(Action<long, long, int> onProgress, Action<string> onStatus, Action<string> onError, Action fallback, CancellationToken token)
		{
			var server = HttpClientFactory.BrowserServerBase;
			try
			{
				var client = HttpClientFactory.Create();
				string body;
				using (var ms = new MemoryStream())
				{
					using (var w = new System.Text.Json.Utf8JsonWriter(ms))
					{
						w.WriteStartObject();
						w.WriteString("mirrorList", download.MirrorList);
						w.WriteString("url", download.URL);
						w.WriteString("sha1", download.SHA1);
						w.WriteString("type", download.Type);
						w.WriteStartObject("extract");
						foreach (var kv in download.Extract)
							w.WriteString(kv.Key, kv.Value);
						w.WriteEndObject();
						w.WriteEndObject();
					}

					body = System.Text.Encoding.UTF8.GetString(ms.ToArray());
				}

				HttpResponseMessage start;
				try
				{
					start = await client.PostAsync(server + "/np-content/install", new StringContent(body, System.Text.Encoding.UTF8, "application/json"), token);
				}
				catch (HttpRequestException)
				{
					start = null;
				}

				if (start == null || !start.IsSuccessStatusCode)
				{
					Log.Write("install", "serve.py content installer unavailable, installing in the browser");
					Game.RunAfterTick(fallback);
					return;
				}

				var job = System.Text.Json.JsonDocument.Parse(await start.Content.ReadAsStringAsync(token)).RootElement.GetProperty("job").GetString();
				Log.Write("install", "serve.py install job " + job);

				string[] files = null;
				while (files == null)
				{
					await Task.Delay(400, token);
					var st = System.Text.Json.JsonDocument.Parse(await client.GetStringAsync(server + "/np-content/status?job=" + job, token)).RootElement;
					var state = st.GetProperty("state").GetString();
					if (st.TryGetProperty("host", out var host) && host.ValueKind == System.Text.Json.JsonValueKind.String)
						downloadHost = host.GetString();

					switch (state)
					{
						case "downloading":
						{
							var total = st.GetProperty("total").GetInt64();
							var read = st.GetProperty("read").GetInt64();
							var pct = total > 0 ? (int)(read * 100 / total) : 0;
							if (read > 0)
								Game.RunAfterTick(() => onProgress(total, read, pct));
							break;
						}

						case "error":
							onError(st.GetProperty("error").GetString());
							return;
						case "done":
							var list = new List<string>();
							foreach (var e in st.GetProperty("files").EnumerateArray())
								list.Add(e.GetString());
							files = list.ToArray();
							break;
						default:
							Game.RunAfterTick(() => { progressBar.Indeterminate = true; getStatusText = () => FluentProvider.GetMessage(Extracting); });
							break;
					}
				}

				// Copy the unpacked files into the (IndexedDB-backed) support dir
				for (var i = 0; i < files.Length; i++)
				{
					var path = files[i];
					onStatus(FluentProvider.GetMessage(ExtractingEntry, "entry", Path.GetFileName(path)));
					var bytes = await client.GetByteArrayAsync(server + "/np-content/file?path=" + Uri.EscapeDataString(path), token);
					var target = Platform.ResolvePath("^SupportDir|" + path);
					Directory.CreateDirectory(Path.GetDirectoryName(target));
					await File.WriteAllBytesAsync(target, bytes, token);
					Log.Write("install", $"Installed {path} ({bytes.Length} bytes)");
				}

				HttpClientFactory.BrowserSyncFs?.Invoke();
				Game.RunAfterTick(() =>
				{
					Ui.CloseWindow();
					onSuccess();
				});
			}
			catch (OperationCanceledException) { }
			catch (Exception e)
			{
				Log.Write("install", "serve.py install failed: " + e);
				onError(e.Message);
			}
		}
	}
}
