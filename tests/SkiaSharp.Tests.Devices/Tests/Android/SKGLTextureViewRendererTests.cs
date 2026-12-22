#nullable enable
using System;
using Android.Opengl;
using Xunit;

namespace SkiaSharp.Views.Android.Tests;

public class SKGLTextureViewRendererTests : AndroidTests
{
	private const int Size = 128;
	private const int MaxGLName = 1024;

	[Fact]
	public void Issue_6098_SurfaceDestroyedDeletesGLObjects()
	{
		using var egl = new OffscreenEgl();
		using var renderer = new Renderer();
		egl.MakeCurrent();
		Assert.Equal(0, CountGLObjects());

		renderer.DrawFrame();
		Assert.NotEqual(0, CountGLObjects());

		renderer.OnSurfaceDestroyed();

		Assert.Equal(0, CountGLObjects());
		Assert.Null(renderer.GRContext);
	}

	[Fact]
	public void Issue_6098_RendersAgainAfterSurfaceDestroyedWithPreservedContext()
	{
		// GLTextureView.PreserveEGLContextOnPause destroys the surface but keeps the EGL context,
		// so OnSurfaceCreated is not called again before the next frame.
		using var egl = new OffscreenEgl();
		using var renderer = new Renderer();
		egl.MakeCurrent();

		for (var i = 0; i < 3; i++)
		{
			renderer.DrawFrame();
			Assert.Equal(SKColors.Red, ReadPixel());

			renderer.OnSurfaceDestroyed();
			Assert.Equal(0, CountGLObjects());
		}
	}

	[Fact]
	public void Issue_6098_SurfaceDestroyedDoesNotDeleteObjectsOfAnotherContext()
	{
		using var egl = new OffscreenEgl();
		using var otherEgl = new OffscreenEgl();
		using var renderer = new Renderer();
		using var otherRenderer = new Renderer();

		egl.MakeCurrent();
		renderer.DrawFrame();

		otherEgl.MakeCurrent();
		otherRenderer.DrawFrame();
		var expected = CountGLObjects();
		Assert.NotEqual(0, expected);

		// The renderer's own context is not current, so it may only abandon its objects.
		renderer.OnSurfaceDestroyed();

		Assert.Null(renderer.GRContext);
		Assert.Equal(expected, CountGLObjects());

		otherRenderer.OnSurfaceDestroyed();
		Assert.Equal(0, CountGLObjects());
	}

	[Fact]
	public void Issue_6098_SurfaceDestroyedWithoutCurrentContextOnlyAbandons()
	{
		using var egl = new OffscreenEgl();
		using var renderer = new Renderer();
		egl.MakeCurrent();
		renderer.DrawFrame();
		var context = renderer.GRContext;

		egl.ClearCurrent();
		renderer.OnSurfaceDestroyed();

		Assert.Null(renderer.GRContext);
		Assert.Equal(IntPtr.Zero, context.Handle);
	}

	private static int CountGLObjects()
	{
		// GL has no way to enumerate names, but drivers hand them out from small numbers up.
		AssertNewNamesAreScanned();

		var count = 0;
		for (var name = 1; name <= MaxGLName; name++)
		{
			if (GLES20.GlIsBuffer(name))
				count++;
			if (GLES20.GlIsTexture(name))
				count++;
			if (GLES20.GlIsFramebuffer(name))
				count++;
			if (GLES20.GlIsRenderbuffer(name))
				count++;
			if (GLES20.GlIsProgram(name))
				count++;
			if (GLES20.GlIsShader(name))
				count++;
		}
		return count;
	}

	// Fails, instead of missing objects, on a driver whose names go beyond the scanned range.
	private static void AssertNewNamesAreScanned()
	{
		var names = new int[6];
		GLES20.GlGenBuffers(1, names, 0);
		GLES20.GlGenTextures(1, names, 1);
		GLES20.GlGenFramebuffers(1, names, 2);
		GLES20.GlGenRenderbuffers(1, names, 3);
		names[4] = GLES20.GlCreateProgram();
		names[5] = GLES20.GlCreateShader(GLES20.GlVertexShader);

		GLES20.GlDeleteBuffers(1, names, 0);
		GLES20.GlDeleteTextures(1, names, 1);
		GLES20.GlDeleteFramebuffers(1, names, 2);
		GLES20.GlDeleteRenderbuffers(1, names, 3);
		GLES20.GlDeleteProgram(names[4]);
		GLES20.GlDeleteShader(names[5]);

		Assert.All(names, name => Assert.InRange(name, 1, MaxGLName));
	}

	private static SKColor ReadPixel()
	{
		var pixel = Java.Nio.ByteBuffer.AllocateDirect(4);
		GLES20.GlReadPixels(1, 1, 1, 1, GLES20.GlRgba, GLES20.GlUnsignedByte, pixel);
		return new SKColor((byte)pixel.Get(0), (byte)pixel.Get(1), (byte)pixel.Get(2), (byte)pixel.Get(3));
	}

	private sealed class Renderer : SKGLTextureViewRenderer
	{
		public void DrawFrame()
		{
			OnSurfaceChanged(null, Size, Size);
			OnDrawFrame(null);
			Assert.Equal(GLES20.GlNoError, GLES20.GlGetError());
		}

		protected override void OnPaintSurface(SKPaintGLSurfaceEventArgs e)
		{
			// Text, a gradient and an antialiased shape need textures, buffers and several programs.
			var canvas = e.Surface.Canvas;
			canvas.Clear(SKColors.Red);
			using var paint = new SKPaint { IsAntialias = true, Color = SKColors.Blue };
			using var font = new SKFont { Size = 24 };
			canvas.DrawText("SkiaSharp", 8, 40, font, paint);
			using var shader = SKShader.CreateLinearGradient(
				new SKPoint(0, 0), new SKPoint(Size, 0),
				new[] { SKColors.Green, SKColors.Yellow }, SKShaderTileMode.Clamp);
			paint.Shader = shader;
			canvas.DrawCircle(Size / 2, Size / 2, 20, paint);
		}
	}

	private sealed class OffscreenEgl : IDisposable
	{
		private readonly EGLDisplay display;
		private readonly EGLContext context;
		private readonly EGLSurface surface;

		public OffscreenEgl()
		{
			display = EGL14.EglGetDisplay(EGL14.EglDefaultDisplay)!;
			var version = new int[2];
			Assert.True(EGL14.EglInitialize(display, version, 0, version, 1));

			var configs = new EGLConfig[1];
			var configCount = new int[1];
			var configAttributes = new[]
			{
				EGL14.EglRenderableType, EGL14.EglOpenglEs2Bit,
				EGL14.EglSurfaceType, EGL14.EglPbufferBit,
				EGL14.EglRedSize, 8,
				EGL14.EglGreenSize, 8,
				EGL14.EglBlueSize, 8,
				EGL14.EglAlphaSize, 8,
				EGL14.EglStencilSize, 8,
				EGL14.EglNone,
			};
			Assert.True(EGL14.EglChooseConfig(display, configAttributes, 0, configs, 0, 1, configCount, 0));
			Assert.Equal(1, configCount[0]);

			context = EGL14.EglCreateContext(display, configs[0], EGL14.EglNoContext,
				new[] { EGL14.EglContextClientVersion, 2, EGL14.EglNone }, 0)!;
			Assert.NotEqual(EGL14.EglNoContext, context);
			surface = EGL14.EglCreatePbufferSurface(display, configs[0],
				new[] { EGL14.EglWidth, Size, EGL14.EglHeight, Size, EGL14.EglNone }, 0)!;
			Assert.NotEqual(EGL14.EglNoSurface, surface);
		}

		public void MakeCurrent() =>
			Assert.True(EGL14.EglMakeCurrent(display, surface, surface, context));

		public void ClearCurrent() =>
			Assert.True(EGL14.EglMakeCurrent(display, EGL14.EglNoSurface, EGL14.EglNoSurface, EGL14.EglNoContext));

		public void Dispose()
		{
			// Do not call eglTerminate: the display is shared with the rest of the process.
			EGL14.EglMakeCurrent(display, EGL14.EglNoSurface, EGL14.EglNoSurface, EGL14.EglNoContext);
			EGL14.EglDestroySurface(display, surface);
			EGL14.EglDestroyContext(display, context);
		}
	}
}
