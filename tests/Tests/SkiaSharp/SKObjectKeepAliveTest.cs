using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;
using Xunit;

namespace SkiaSharp.Tests
{
	// Regression guard for issue #2821: a wrapper must stay alive until the native call that
	// uses its handle has returned.
	//
	// The window between reading `Handle` and entering the native call is tiny, so hammering the
	// GC from another thread rarely hits it for short native calls. These tests hit it
	// deterministically instead: `Handle` is virtual, so a derived wrapper can run a full GC
	// (including finalizers) right after the handle was read. If the member under test doesn't
	// keep the wrapper alive, its finalizer deletes the native object at that point, before the
	// native call has even started.
	//
	// The JIT only shortens the lifetime of `this` and of arguments in optimized code, so the
	// members are called often enough to reach tier 1 first. In a Debug build the tests pass
	// regardless.
	[Collection (HandleDictionaryThreadingCollection.Name)]
	public class SKObjectKeepAliveTest : SKTest
	{
		private static readonly Dictionary<string, Action> members = new Dictionary<string, Action> {
			["SKFontStyle.Weight"] = FontStyleWeight,
			["SKFontStyle.Width"] = FontStyleWidth,
			["SKFontStyle.Slant"] = FontStyleSlant,
			["SKSurfaceProperties.Flags"] = SurfacePropertiesFlags,
			["SKSurfaceProperties.PixelGeometry"] = SurfacePropertiesPixelGeometry,
			["SKColorSpaceIccProfile.Size"] = IccProfileSize,
			["SKColorSpaceIccProfile.Buffer"] = IccProfileBuffer,
			["SKColorSpaceIccProfile.ToColorSpaceXyz"] = IccProfileToColorSpaceXyz,
			["SKCanvas.SaveLayer"] = CanvasSaveLayer,
		};

		private static readonly Lazy<bool> optimizedMembers = new Lazy<bool> (OptimizeMembers);

		public static TheoryData<string> Members {
			get {
				var data = new TheoryData<string> ();
				foreach (var member in members.Keys)
					data.Add (member);
				return data;
			}
		}

		[Theory]
		[MemberData (nameof (Members))]
		public void MemberKeepsWrapperAliveAcrossNativeCall (string member)
		{
			SkipOnPlatform (IsBrowser, "WASM is single-threaded; this test requires a finalizer thread");

			Assert.True (optimizedMembers.Value);

			// Finalize the wrappers from earlier calls first, so that the probe only sees the one
			// under test.
			GC.Collect ();
			GC.WaitForPendingFinalizers ();

			GCProbe.Arm ();
			try {
				members[member] ();
				Assert.True (GCProbe.WasTriggered);
				Assert.False (GCProbe.WasFreedBeforeNativeCall);
			} finally {
				GCProbe.Disarm ();
			}
		}

		// Tiered compilation replaces the code in the background after enough calls, and with
		// dynamic PGO it does so in several steps.
		private static bool OptimizeMembers ()
		{
			for (var round = 0; round < 10; round++) {
				for (var i = 0; i < 50; i++) {
					foreach (var member in members.Values)
						member ();
				}
				Thread.Sleep (150);
			}
			return true;
		}

		// The wrappers are temporaries with no other root, so only the called member can keep
		// them alive. NoInlining keeps them out of the caller's frame.

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void FontStyleWeight () => _ = new GCFontStyle ().Weight;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void FontStyleWidth () => _ = new GCFontStyle ().Width;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void FontStyleSlant () => _ = new GCFontStyle ().Slant;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void SurfacePropertiesFlags () => _ = new GCSurfaceProperties ().Flags;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void SurfacePropertiesPixelGeometry () => _ = new GCSurfaceProperties ().PixelGeometry;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void IccProfileSize () => _ = new GCIccProfile ().Size;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void IccProfileBuffer () => _ = new GCIccProfile ().Buffer;

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void IccProfileToColorSpaceXyz () => new GCIccProfile ().ToColorSpaceXyz (out _);

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void CanvasSaveLayer ()
		{
			using var bitmap = new SKBitmap (4, 4);
			using var canvas = new GCCanvas (bitmap);
			SaveLayer (canvas);
			canvas.Restore ();
		}

		// The record lives on the heap, so that it isn't kept alive by the caller's stack frame.
		[MethodImpl (MethodImplOptions.NoInlining)]
		private static void SaveLayer (SKCanvas canvas) => canvas.SaveLayer (in CreateRecord ().Value);

		[MethodImpl (MethodImplOptions.NoInlining)]
		private static StrongBox<SKCanvasSaveLayerRec> CreateRecord () =>
			new StrongBox<SKCanvasSaveLayerRec> (new SKCanvasSaveLayerRec { Paint = new TrackedPaint () });

		private static class GCProbe
		{
			private static bool isArmed;
			private static bool isInNativeCall;

			public static bool WasTriggered { get; private set; }

			public static bool WasFreedBeforeNativeCall { get; private set; }

			public static void Arm ()
			{
				WasTriggered = false;
				WasFreedBeforeNativeCall = false;
				isArmed = true;
			}

			public static void Disarm () => isArmed = false;

			// Called right after a handle was read.
			public static IntPtr OnHandleRead (IntPtr handle, bool isReady)
			{
				if (isArmed && isReady) {
					isArmed = false;
					WasTriggered = true;
					isInNativeCall = true;
					GC.Collect ();
					GC.WaitForPendingFinalizers ();
					isInNativeCall = false;
				}
				return handle;
			}

			// Called on the finalizer thread, which the probe waits for.
			public static void OnFreed ()
			{
				if (isInNativeCall)
					WasFreedBeforeNativeCall = true;
			}
		}

		private class GCFontStyle : SKFontStyle
		{
			private readonly bool isReady;

			public GCFontStyle () => isReady = true;

			public override IntPtr Handle {
				get => GCProbe.OnHandleRead (base.Handle, isReady);
				protected set => base.Handle = value;
			}

			protected override void DisposeNative ()
			{
				GCProbe.OnFreed ();
				base.DisposeNative ();
			}
		}

		private class GCSurfaceProperties : SKSurfaceProperties
		{
			private readonly bool isReady;

			public GCSurfaceProperties ()
				: base (SKPixelGeometry.RgbHorizontal) => isReady = true;

			public override IntPtr Handle {
				get => GCProbe.OnHandleRead (base.Handle, isReady);
				protected set => base.Handle = value;
			}

			protected override void DisposeNative ()
			{
				GCProbe.OnFreed ();
				base.DisposeNative ();
			}
		}

		private class GCIccProfile : SKColorSpaceIccProfile
		{
			private readonly bool isReady;

			public GCIccProfile () => isReady = true;

			public override IntPtr Handle {
				get => GCProbe.OnHandleRead (base.Handle, isReady);
				protected set => base.Handle = value;
			}

			protected override void DisposeNative ()
			{
				GCProbe.OnFreed ();
				base.DisposeNative ();
			}
		}

		private class GCCanvas : SKCanvas
		{
			private readonly bool isReady;

			public GCCanvas (SKBitmap bitmap)
				: base (bitmap) => isReady = true;

			public override IntPtr Handle {
				get => GCProbe.OnHandleRead (base.Handle, isReady);
				protected set => base.Handle = value;
			}
		}

		private class TrackedPaint : SKPaint
		{
			protected override void DisposeNative ()
			{
				GCProbe.OnFreed ();
				base.DisposeNative ();
			}
		}
	}
}
