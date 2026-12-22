# Issue Triage Report — #6098

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-22T02:40:57Z |
| Type | type/bug (0.99 (99%)) |
| Area | area/SkiaSharp.Views (0.99 (99%)) |
| Suggested action | needs-investigation (0.94 (94%)) |

**Issue Summary:** Reporter observes native heap growth when Android SKGLTextureView surfaces are repeatedly torn down on an API 37 emulator, because the renderer abandons its GRContext without releasing Skia-created OpenGL resources while the EGL context is still current.

**Analysis:** The Android texture-view teardown path calls SKGLTextureViewRenderer.OnSurfaceDestroyed at lines 134-137, which immediately calls FreeContext and disposes GRContext. GRContext.DisposeNative at lines 25-30 always invokes AbandonContext with releaseResources false, so Skia does not issue backend deletion calls. GLTextureView.EglHelper.DestroySurface at lines 825-847 invokes the renderer callback before eglMakeCurrent clears the context, making this callback the appropriate place to release resources before disposing; generic Dispose/finalizer behavior should remain non-releasing because it may run without a current GL context.

**Recommendations:** **needs-investigation** — The issue has strong evidence and a clear likely fix, but the release-resources call needs Android emulator and device validation before implementation is considered safe.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/SkiaSharp.Views |
| Platforms | os/Android |
| Backends | backend/OpenGL |
| Tenets | tenet/performance, tenet/reliability |
| Perf | perf/memory-leak |
| Partner | — |

## Evidence

### Reproduction

1. Create an Android page containing several SKGLView or SKGLTextureView instances that draw text and shapes.
2. Repeatedly push and pop the page approximately 20 times on an Android emulator.
3. Run .NET and Java garbage collection, then compare Android.OS.Debug.NativeHeapAllocatedSize before and after the visits.
4. Compare teardown with and without releasing GRContext resources while the EGL context is current.

**Environment:** SkiaSharp 4.159.0 and main as of 2026-12-08; Android emulator API 37, Medium_Tablet, arm64, gfxstream/libOpenglCodecCommon; also tested on Samsung Galaxy S9 and Galaxy Tab A7 without measurable growth.

**Related issues:** #4580, #1683, #576, #2647

**Repository links:**
- https://github.com/dotnet/SkiaSharp/issues/4580 — Related open report of unreleased GPU resources in the Blazor SKGLView path.
- https://github.com/dotnet/SkiaSharp/issues/1683 — Related Android/iOS-era report of SKGLView memory leakage versus CPU rendering.
- https://github.com/dotnet/SkiaSharp/issues/576 — Related report of GPU-accelerated SKSurface memory leaks.

**Code snippets:**

```csharp
The reporter's workaround calls GRContext.AbandonContext(releaseResources: true) during OnSurfaceDestroyed before the base renderer frees the context.
```

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | high |
| Regression claimed | False |
| Error type | memory-leak |
| Error message | Native heap grows by approximately 690-860 KB per page visit with three GPU views, and about 2 MB per visit in the reported application. |
| Repro quality | partial |
| Target frameworks | net10.0, net11.0 |

### Version Analysis

| Field | Value |
|-------|-------|
| Mentioned versions | 4.159.0, 3.0 |
| Worked in | — |
| Broke in | — |
| Current relevance | likely |
| Relevance reason | The issue body states the path is unchanged on main, and current source still calls FreeContext from OnSurfaceDestroyed while GRContext.DisposeNative uses the non-releasing abandon operation. |

### Regression

| Field | Value |
|-------|-------|
| Is regression | False |
| Confidence | 0.90 (90%) |
| Reason | The reporter explicitly says the behavior has existed since at least the 3.0 refactoring and does not identify a previously working version. |
| Worked in version | unknown |
| Broke in version | at least 3.0 |

## Analysis

### Technical Summary

The Android texture-view teardown path calls SKGLTextureViewRenderer.OnSurfaceDestroyed at lines 134-137, which immediately calls FreeContext and disposes GRContext. GRContext.DisposeNative at lines 25-30 always invokes AbandonContext with releaseResources false, so Skia does not issue backend deletion calls. GLTextureView.EglHelper.DestroySurface at lines 825-847 invokes the renderer callback before eglMakeCurrent clears the context, making this callback the appropriate place to release resources before disposing; generic Dispose/finalizer behavior should remain non-releasing because it may run without a current GL context.

### Rationale

This is a reproducible native-memory leak in the Android OpenGL view lifecycle, not an ordinary usage question: the issue supplies a repeatable page teardown scenario, platform/driver measurements, and a reduction to a specific source path. The most specific labels are the Android views area, OpenGL backend, performance/memory-leak, and reliability. The issue needs implementation and device/emulator validation rather than closure; no prior fix was found in the related issue search.

### Key Signals

- "OnSurfaceDestroyed() calls FreeContext(), which disposes the GRContext." — **source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/SKGLTextureViewRenderer.cs:132-137** (The renderer teardown is the direct entry point for the reported leak.)
- "DisposeNative() calls AbandonContext() without releaseResources." — **binding/SkiaSharp/GRContext.cs:23-30** (The generic disposal path intentionally skips backend resource deletion.)
- "The renderer callback runs before DestroySurfaceImpl makes no EGL context current." — **source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs:825-847** (The callback has the required current-context window to release GL resources safely.)
- "The emulator grows by hundreds of KB to a few MB per page visit, while the proposed workaround reports approximately zero growth." — **issue body** (The impact is measurable and driver-dependent, with a strong causal signal.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/SKGLTextureViewRenderer.cs` | 132-156 | direct | OnSurfaceDestroyed directly calls FreeContext; FreeContext disposes the surface, render target, and GRContext without first requesting releaseResources=true. |
| `binding/SkiaSharp/GRContext.cs` | 23-30 | direct | GRContext.DisposeNative invokes the parameterless AbandonContext, whose default is releaseResources=false. |
| `binding/SkiaSharp/GRContext.cs` | 174-183 | direct | The public API documents that releaseResources=true cleans allocated resources while the context is still usable, whereas false avoids backend calls. |
| `source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs` | 825-847 | direct | EglHelper.DestroySurface invokes renderer.OnSurfaceDestroyed before DestroySurfaceImpl calls EglMakeCurrent with EGL_NO_CONTEXT. |
| `source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs` | 248-252 | related | SurfaceTexture destruction routes into the GL thread's OnSurfaceDestroyed lifecycle callback. |

### Workarounds

- Override the renderer's surface-destroy callback and call GRContext.AbandonContext(releaseResources: true) while the EGL context is current, then allow the normal FreeContext teardown to run.
- Use the CPU-backed SKCanvasView instead of SKGLTextureView when GPU rendering is not required, avoiding the affected OpenGL resource lifecycle.

### Next Questions

- Does releaseResources=true remain safe across all Android EGL implementations used by SKGLTextureView?
- Should OnSurfaceCreated use the same release-before-dispose behavior when replacing a context?
- Can an automated Android emulator test measure resource cleanup without making the suite dependent on driver-specific native heap accounting?

### Resolution Proposals

**Hypothesis:** SKGLTextureViewRenderer disposes its GRContext through the generic non-releasing path even though OnSurfaceDestroyed runs on the GL thread with a current EGL context, leaving driver-side and Skia-created GL allocations unreleased on some Android drivers.

1. **Release GPU resources during surface teardown** — fix, confidence 0.88 (88%), cost/s, validated=untested
   - In SKGLTextureViewRenderer.OnSurfaceDestroyed, invoke GRContext.AbandonContext with releaseResources=true before FreeContext disposes the context. Keep generic GRContext.DisposeNative behavior unchanged because disposal and finalization can occur without a current backend context.
2. **Use CPU rendering as a temporary mitigation** — workaround, confidence 0.90 (90%), cost/xs, validated=untested
   - Replace the affected GPU view with SKCanvasView on pages that do not require OpenGL acceleration. This avoids the GL context teardown path but is not suitable when GPU rendering is required.

**Recommended proposal:** Release GPU resources during surface teardown

**Why:** It addresses the specific current-context window identified in the source and preserves the existing safe behavior for generic disposal and finalization.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | needs-investigation |
| Confidence | 0.94 (94%) |
| Reason | The issue has strong evidence and a clear likely fix, but the release-resources call needs Android emulator and device validation before implementation is considered safe. |
| Suggested repro platform | linux |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.99 (99%) | Apply the classified bug, Android, views, OpenGL, performance, reliability, and memory-leak labels. | labels=type/bug, area/SkiaSharp.Views, os/Android, backend/OpenGL, tenet/performance, tenet/reliability, perf/memory-leak, triage/triaged |
| link-related | low | 0.80 (80%) | Cross-reference related GPU resource and SKGLView memory-leak reports. | linkedIssue=#4580 |

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 6098,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-22T02:40:57Z",
    "currentLabels": []
  },
  "summary": "Reporter observes native heap growth when Android SKGLTextureView surfaces are repeatedly torn down on an API 37 emulator, because the renderer abandons its GRContext without releasing Skia-created OpenGL resources while the EGL context is still current.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.99
    },
    "area": {
      "value": "area/SkiaSharp.Views",
      "confidence": 0.99
    },
    "platforms": [
      "os/Android"
    ],
    "backends": [
      "backend/OpenGL"
    ],
    "tenets": [
      "tenet/performance",
      "tenet/reliability"
    ],
    "perf": [
      "perf/memory-leak"
    ]
  },
  "evidence": {
    "bugSignals": {
      "severity": "high",
      "regressionClaimed": false,
      "errorType": "memory-leak",
      "errorMessage": "Native heap grows by approximately 690-860 KB per page visit with three GPU views, and about 2 MB per visit in the reported application.",
      "reproQuality": "partial",
      "targetFrameworks": [
        "net10.0",
        "net11.0"
      ]
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "Create an Android page containing several SKGLView or SKGLTextureView instances that draw text and shapes.",
        "Repeatedly push and pop the page approximately 20 times on an Android emulator.",
        "Run .NET and Java garbage collection, then compare Android.OS.Debug.NativeHeapAllocatedSize before and after the visits.",
        "Compare teardown with and without releasing GRContext resources while the EGL context is current."
      ],
      "codeSnippets": [
        "The reporter's workaround calls GRContext.AbandonContext(releaseResources: true) during OnSurfaceDestroyed before the base renderer frees the context."
      ],
      "environmentDetails": "SkiaSharp 4.159.0 and main as of 2026-12-08; Android emulator API 37, Medium_Tablet, arm64, gfxstream/libOpenglCodecCommon; also tested on Samsung Galaxy S9 and Galaxy Tab A7 without measurable growth.",
      "relatedIssues": [
        4580,
        1683,
        576,
        2647
      ],
      "repoLinks": [
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/4580",
          "description": "Related open report of unreleased GPU resources in the Blazor SKGLView path."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/1683",
          "description": "Related Android/iOS-era report of SKGLView memory leakage versus CPU rendering."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/576",
          "description": "Related report of GPU-accelerated SKSurface memory leaks."
        }
      ]
    },
    "versionAnalysis": {
      "mentionedVersions": [
        "4.159.0",
        "3.0"
      ],
      "currentRelevance": "likely",
      "relevanceReason": "The issue body states the path is unchanged on main, and current source still calls FreeContext from OnSurfaceDestroyed while GRContext.DisposeNative uses the non-releasing abandon operation."
    },
    "regression": {
      "isRegression": false,
      "confidence": 0.9,
      "reason": "The reporter explicitly says the behavior has existed since at least the 3.0 refactoring and does not identify a previously working version.",
      "workedInVersion": "unknown",
      "brokeInVersion": "at least 3.0"
    }
  },
  "analysis": {
    "summary": "The Android texture-view teardown path calls SKGLTextureViewRenderer.OnSurfaceDestroyed at lines 134-137, which immediately calls FreeContext and disposes GRContext. GRContext.DisposeNative at lines 25-30 always invokes AbandonContext with releaseResources false, so Skia does not issue backend deletion calls. GLTextureView.EglHelper.DestroySurface at lines 825-847 invokes the renderer callback before eglMakeCurrent clears the context, making this callback the appropriate place to release resources before disposing; generic Dispose/finalizer behavior should remain non-releasing because it may run without a current GL context.",
    "rationale": "This is a reproducible native-memory leak in the Android OpenGL view lifecycle, not an ordinary usage question: the issue supplies a repeatable page teardown scenario, platform/driver measurements, and a reduction to a specific source path. The most specific labels are the Android views area, OpenGL backend, performance/memory-leak, and reliability. The issue needs implementation and device/emulator validation rather than closure; no prior fix was found in the related issue search.",
    "keySignals": [
      {
        "text": "OnSurfaceDestroyed() calls FreeContext(), which disposes the GRContext.",
        "source": "source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/SKGLTextureViewRenderer.cs:132-137",
        "interpretation": "The renderer teardown is the direct entry point for the reported leak."
      },
      {
        "text": "DisposeNative() calls AbandonContext() without releaseResources.",
        "source": "binding/SkiaSharp/GRContext.cs:23-30",
        "interpretation": "The generic disposal path intentionally skips backend resource deletion."
      },
      {
        "text": "The renderer callback runs before DestroySurfaceImpl makes no EGL context current.",
        "source": "source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs:825-847",
        "interpretation": "The callback has the required current-context window to release GL resources safely."
      },
      {
        "text": "The emulator grows by hundreds of KB to a few MB per page visit, while the proposed workaround reports approximately zero growth.",
        "source": "issue body",
        "interpretation": "The impact is measurable and driver-dependent, with a strong causal signal."
      }
    ],
    "codeInvestigation": [
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/SKGLTextureViewRenderer.cs",
        "lines": "132-156",
        "finding": "OnSurfaceDestroyed directly calls FreeContext; FreeContext disposes the surface, render target, and GRContext without first requesting releaseResources=true.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/GRContext.cs",
        "lines": "23-30",
        "finding": "GRContext.DisposeNative invokes the parameterless AbandonContext, whose default is releaseResources=false.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/GRContext.cs",
        "lines": "174-183",
        "finding": "The public API documents that releaseResources=true cleans allocated resources while the context is still usable, whereas false avoids backend calls.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs",
        "lines": "825-847",
        "finding": "EglHelper.DestroySurface invokes renderer.OnSurfaceDestroyed before DestroySurfaceImpl calls EglMakeCurrent with EGL_NO_CONTEXT.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views/Platform/Android/GLTextureView.cs",
        "lines": "248-252",
        "finding": "SurfaceTexture destruction routes into the GL thread's OnSurfaceDestroyed lifecycle callback.",
        "relevance": "related"
      }
    ],
    "workarounds": [
      "Override the renderer's surface-destroy callback and call GRContext.AbandonContext(releaseResources: true) while the EGL context is current, then allow the normal FreeContext teardown to run.",
      "Use the CPU-backed SKCanvasView instead of SKGLTextureView when GPU rendering is not required, avoiding the affected OpenGL resource lifecycle."
    ],
    "nextQuestions": [
      "Does releaseResources=true remain safe across all Android EGL implementations used by SKGLTextureView?",
      "Should OnSurfaceCreated use the same release-before-dispose behavior when replacing a context?",
      "Can an automated Android emulator test measure resource cleanup without making the suite dependent on driver-specific native heap accounting?"
    ],
    "resolution": {
      "hypothesis": "SKGLTextureViewRenderer disposes its GRContext through the generic non-releasing path even though OnSurfaceDestroyed runs on the GL thread with a current EGL context, leaving driver-side and Skia-created GL allocations unreleased on some Android drivers.",
      "proposals": [
        {
          "title": "Release GPU resources during surface teardown",
          "description": "In SKGLTextureViewRenderer.OnSurfaceDestroyed, invoke GRContext.AbandonContext with releaseResources=true before FreeContext disposes the context. Keep generic GRContext.DisposeNative behavior unchanged because disposal and finalization can occur without a current backend context.",
          "category": "fix",
          "validated": "untested",
          "confidence": 0.88,
          "effort": "cost/s"
        },
        {
          "title": "Use CPU rendering as a temporary mitigation",
          "description": "Replace the affected GPU view with SKCanvasView on pages that do not require OpenGL acceleration. This avoids the GL context teardown path but is not suitable when GPU rendering is required.",
          "category": "workaround",
          "validated": "untested",
          "confidence": 0.9,
          "effort": "cost/xs"
        }
      ],
      "recommendedProposal": "Release GPU resources during surface teardown",
      "recommendedReason": "It addresses the specific current-context window identified in the source and preserves the existing safe behavior for generic disposal and finalization."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "needs-investigation",
      "confidence": 0.94,
      "reason": "The issue has strong evidence and a clear likely fix, but the release-resources call needs Android emulator and device validation before implementation is considered safe.",
      "suggestedReproPlatform": "linux"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply the classified bug, Android, views, OpenGL, performance, reliability, and memory-leak labels.",
        "risk": "low",
        "confidence": 0.99,
        "labels": [
          "type/bug",
          "area/SkiaSharp.Views",
          "os/Android",
          "backend/OpenGL",
          "tenet/performance",
          "tenet/reliability",
          "perf/memory-leak",
          "triage/triaged"
        ]
      },
      {
        "type": "link-related",
        "description": "Cross-reference related GPU resource and SKGLView memory-leak reports.",
        "risk": "low",
        "confidence": 0.8,
        "linkedIssue": 4580
      }
    ]
  }
}
```

</details>
