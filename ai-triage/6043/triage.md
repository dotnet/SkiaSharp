# Issue Triage Report — #6043

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-21T02:41:06Z |
| Type | type/bug (0.99 (99%)) |
| Area | area/SkiaSharp.Views (0.96 (96%)) |
| Suggested action | needs-investigation (0.91 (91%)) |

**Issue Summary:** On WinUI at display scaling above 100%, SKXamlCanvas can render its first frame at 1x because layout and queued invalidation occur before Loaded initializes Dpi from XamlRoot.RasterizationScale.

**Analysis:** This is a real WinUI raster-rendering timing bug. SKXamlCanvas starts with Dpi=1; OnSizeChanged queues DoInvalidate, while OnLoaded is the first place that reads XamlRoot.RasterizationScale. A late-laid-out control can therefore create a 1x bitmap before Loaded, and the ImageBrush's inverse-Dpi transform displays it shrunk until another invalidation recreates it at the correct scale.

**Recommendations:** **needs-investigation** — The defect is reproducible and the stale-Dpi source path is clear, but the exact shared lifecycle fix and regression-test strategy should be confirmed before implementation.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/SkiaSharp.Views |
| Platforms | os/Windows-WinUI |
| Backends | backend/Raster |
| Tenets | tenet/reliability |
| Perf | — |
| Partner | — |
| Current labels | type/bug |

## Evidence

### Reproduction

1. Run the supplied WinUI 3 repro at 125% or 150% display scaling.
2. Add SKXamlCanvas instances from CompositionTarget.Rendering so they are laid out before Loaded.
3. Observe the first bitmap at DIP dimensions and the shrunk top-left frame until the next repaint.

**Environment:** SkiaSharp 4.159.0; Windows 11 26H2 build 26300; Windows App SDK 2.5.1; .NET SDK 11.0.101; also observed through SkiaSharp.Views.Maui.Controls on Windows.

**Related issues:** #2341, #2967, #4275

**Repository links:**
- https://github.com/hyvanmielenpelit/skxamlcanvas-first-paint-wrong-scale — Minimal WinUI 3 reproduction supplied by the reporter
- https://github.com/dotnet/SkiaSharp/issues/2341 — Related WinUI scale delay during queued invalidation
- https://github.com/dotnet/SkiaSharp/issues/2967 — Related WinUI SKXamlCanvas lifecycle/DPI initialization issue
- https://github.com/dotnet/SkiaSharp/issues/4275 — Related WinUI rendering delay from dispatcher-queued invalidation

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | medium |
| Regression claimed | False |
| Error type | wrong-output |
| Error message | First frame is rendered at 1x and displayed at 1/RasterizationScale until a later repaint. |
| Repro quality | complete |
| Target frameworks | net10.0-windows10.0.19041.0 |

### Version Analysis

| Field | Value |
|-------|-------|
| Mentioned versions | 4.159.0, main |
| Worked in | — |
| Broke in | — |
| Current relevance | likely |
| Relevance reason | The current shared SKXamlCanvas implementation still initializes Dpi from XamlRoot only in OnLoaded and uses Dpi in CreateSize, matching the reported failure path. |

## Analysis

### Technical Summary

This is a real WinUI raster-rendering timing bug. SKXamlCanvas starts with Dpi=1; OnSizeChanged queues DoInvalidate, while OnLoaded is the first place that reads XamlRoot.RasterizationScale. A late-laid-out control can therefore create a 1x bitmap before Loaded, and the ImageBrush's inverse-Dpi transform displays it shrunk until another invalidation recreates it at the correct scale.

### Rationale

The issue contains a minimal external repro, exact logs, a screenshot, platform/version details, and a clear expected-versus-actual result. The source path directly confirms the stale-Dpi ordering, so it is a medium-severity wrong-output reliability bug rather than a usage question or duplicate. The related issues concern the same queued-render timing family but do not describe this exact pre-Loaded first-frame scale failure.

### Key Signals

- "late ... paint 1: Loaded=False Dpi=1 XamlRoot.RasterizationScale=1.25 bitmap=334x40" — **issue body** (The first paint demonstrably uses the default Dpi instead of the already available XamlRoot scale.)
- "late ... paint 2: Loaded=True Dpi=1.25 ... bitmap=417x50" — **issue body** (A subsequent invalidation corrects the bitmap dimensions, confirming the defect is ordering/timing rather than persistent scaling math.)
- "Dpi starts at 1 and is set from XamlRoot.RasterizationScale only in OnLoaded" — **issue body and source** (The reported root cause matches the current implementation.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs` | 92-96 | direct | Dpi is a private-set property initialized to 1, so a newly constructed WinUI canvas has no display-specific scale before lifecycle initialization. |
| `source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs` | 186-197 | direct | OnXamlRootChanged reads XamlRoot.RasterizationScale, updates the brush transform, and invalidates, but it is not called for WinUI until OnLoaded invokes it. |
| `source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs` | 205-208, 210-228 | direct | OnSizeChanged only calls Invalidate, while OnLoaded later performs XamlRoot hookup and DPI initialization; this permits a queued paint between layout and Loaded. |
| `source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs` | 250-318 | direct | Invalidate queues DoInvalidate and CreateSize multiplies ActualWidth/ActualHeight by the current Dpi, so stale Dpi creates a DIP-sized bitmap; the brush is configured with Stretch.None and inverse-Dpi scaling. |
| `source/SkiaSharp.Views/SkiaSharp.Views.WinUI/SkiaSharp.Views.WinUI.csproj` | 1-31 | context | The WinUI package compiles the shared WinRT SKXamlCanvas implementation with WINUI defined, confirming this is the implementation used by SkiaSharp.Views.WinUI. |

### Workarounds

- Avoid creating or showing canvases during the late layout phase; defer adding them until after Loaded or until a dispatcher callback after the layout tick.
- Request an explicit Invalidate after Loaded or after the canvas enters the visual tree so the bitmap is recreated with the XamlRoot scale; this may still leave the initial frame visible briefly.
- The reporter's application workaround refreshes Dpi during SizeChanged, but it relies on reflection against private members and is fragile across releases.

### Next Questions

- Should the shared fix refresh Dpi at the start of OnSizeChanged, or should CreateSize derive the effective scale directly from XamlRoot when available?
- Does the same pre-Loaded ordering affect the shared UWP path on systems where XamlRoot is available?
- Can a regression test exercise the lifecycle ordering without requiring a full WinUI display test?

### Resolution Proposals

**Hypothesis:** The first queued invalidation can run after layout but before Loaded, so Dpi remains 1 even though XamlRoot already exposes the actual RasterizationScale.

1. **Refresh XamlRoot scale before size invalidation** — fix, confidence 0.90 (90%), cost/s, validated=untested
   - When OnSizeChanged runs and XamlRoot is available, synchronize Dpi and the brush transform from XamlRoot.RasterizationScale before queuing the paint. Avoid redundant invalidation if the size handler can enqueue the paint itself.
2. **Use the current XamlRoot scale while creating the bitmap** — fix, confidence 0.84 (84%), cost/s, validated=untested
   - Have CreateSize use XamlRoot.RasterizationScale when available and fall back to Dpi otherwise, while ensuring the brush transform uses the same effective value.
3. **Defer first presentation until DPI initialization** — workaround, confidence 0.72 (72%), cost/s, validated=untested
   - As a defensive alternative, avoid presenting or paint only after the canvas has been loaded and XamlRoot scale initialization has completed.

**Recommended proposal:** Refresh XamlRoot scale before size invalidation

**Why:** It addresses the ordering defect at the earliest lifecycle point that already precedes the queued paint, preserves the existing Loaded subscription for later root changes, and avoids relying on reflection or delaying UI content.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | needs-investigation |
| Confidence | 0.91 (91%) |
| Reason | The defect is reproducible and the stale-Dpi source path is clear, but the exact shared lifecycle fix and regression-test strategy should be confirmed before implementation. |
| Suggested repro platform | windows |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.98 (98%) | Apply the bug, WinUI, views, raster, reliability, and triaged labels derived from this analysis. | labels=type/bug, area/SkiaSharp.Views, os/Windows-WinUI, backend/Raster, tenet/reliability, triage/triaged |
| link-related | low | 0.91 (91%) | Cross-reference related WinUI queued-render and DPI lifecycle reports. | linkedIssue=#4275 |

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 6043,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-21T02:41:06Z",
    "currentLabels": [
      "type/bug"
    ]
  },
  "summary": "On WinUI at display scaling above 100%, SKXamlCanvas can render its first frame at 1x because layout and queued invalidation occur before Loaded initializes Dpi from XamlRoot.RasterizationScale.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.99
    },
    "area": {
      "value": "area/SkiaSharp.Views",
      "confidence": 0.96
    },
    "platforms": [
      "os/Windows-WinUI"
    ],
    "backends": [
      "backend/Raster"
    ],
    "tenets": [
      "tenet/reliability"
    ]
  },
  "evidence": {
    "bugSignals": {
      "severity": "medium",
      "regressionClaimed": false,
      "errorType": "wrong-output",
      "errorMessage": "First frame is rendered at 1x and displayed at 1/RasterizationScale until a later repaint.",
      "reproQuality": "complete",
      "targetFrameworks": [
        "net10.0-windows10.0.19041.0"
      ]
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "Run the supplied WinUI 3 repro at 125% or 150% display scaling.",
        "Add SKXamlCanvas instances from CompositionTarget.Rendering so they are laid out before Loaded.",
        "Observe the first bitmap at DIP dimensions and the shrunk top-left frame until the next repaint."
      ],
      "environmentDetails": "SkiaSharp 4.159.0; Windows 11 26H2 build 26300; Windows App SDK 2.5.1; .NET SDK 11.0.101; also observed through SkiaSharp.Views.Maui.Controls on Windows.",
      "relatedIssues": [
        2341,
        2967,
        4275
      ],
      "repoLinks": [
        {
          "url": "https://github.com/hyvanmielenpelit/skxamlcanvas-first-paint-wrong-scale",
          "description": "Minimal WinUI 3 reproduction supplied by the reporter"
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/2341",
          "description": "Related WinUI scale delay during queued invalidation"
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/2967",
          "description": "Related WinUI SKXamlCanvas lifecycle/DPI initialization issue"
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/4275",
          "description": "Related WinUI rendering delay from dispatcher-queued invalidation"
        }
      ]
    },
    "versionAnalysis": {
      "mentionedVersions": [
        "4.159.0",
        "main"
      ],
      "currentRelevance": "likely",
      "relevanceReason": "The current shared SKXamlCanvas implementation still initializes Dpi from XamlRoot only in OnLoaded and uses Dpi in CreateSize, matching the reported failure path."
    }
  },
  "analysis": {
    "summary": "This is a real WinUI raster-rendering timing bug. SKXamlCanvas starts with Dpi=1; OnSizeChanged queues DoInvalidate, while OnLoaded is the first place that reads XamlRoot.RasterizationScale. A late-laid-out control can therefore create a 1x bitmap before Loaded, and the ImageBrush's inverse-Dpi transform displays it shrunk until another invalidation recreates it at the correct scale.",
    "rationale": "The issue contains a minimal external repro, exact logs, a screenshot, platform/version details, and a clear expected-versus-actual result. The source path directly confirms the stale-Dpi ordering, so it is a medium-severity wrong-output reliability bug rather than a usage question or duplicate. The related issues concern the same queued-render timing family but do not describe this exact pre-Loaded first-frame scale failure.",
    "keySignals": [
      {
        "text": "late ... paint 1: Loaded=False Dpi=1 XamlRoot.RasterizationScale=1.25 bitmap=334x40",
        "source": "issue body",
        "interpretation": "The first paint demonstrably uses the default Dpi instead of the already available XamlRoot scale."
      },
      {
        "text": "late ... paint 2: Loaded=True Dpi=1.25 ... bitmap=417x50",
        "source": "issue body",
        "interpretation": "A subsequent invalidation corrects the bitmap dimensions, confirming the defect is ordering/timing rather than persistent scaling math."
      },
      {
        "text": "Dpi starts at 1 and is set from XamlRoot.RasterizationScale only in OnLoaded",
        "source": "issue body and source",
        "interpretation": "The reported root cause matches the current implementation."
      }
    ],
    "codeInvestigation": [
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs",
        "lines": "92-96",
        "finding": "Dpi is a private-set property initialized to 1, so a newly constructed WinUI canvas has no display-specific scale before lifecycle initialization.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs",
        "lines": "186-197",
        "finding": "OnXamlRootChanged reads XamlRoot.RasterizationScale, updates the brush transform, and invalidates, but it is not called for WinUI until OnLoaded invokes it.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs",
        "lines": "205-208, 210-228",
        "finding": "OnSizeChanged only calls Invalidate, while OnLoaded later performs XamlRoot hookup and DPI initialization; this permits a queued paint between layout and Loaded.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views.WinRT.Shared/SKXamlCanvas.cs",
        "lines": "250-318",
        "finding": "Invalidate queues DoInvalidate and CreateSize multiplies ActualWidth/ActualHeight by the current Dpi, so stale Dpi creates a DIP-sized bitmap; the brush is configured with Stretch.None and inverse-Dpi scaling.",
        "relevance": "direct"
      },
      {
        "file": "source/SkiaSharp.Views/SkiaSharp.Views.WinUI/SkiaSharp.Views.WinUI.csproj",
        "lines": "1-31",
        "finding": "The WinUI package compiles the shared WinRT SKXamlCanvas implementation with WINUI defined, confirming this is the implementation used by SkiaSharp.Views.WinUI.",
        "relevance": "context"
      }
    ],
    "workarounds": [
      "Avoid creating or showing canvases during the late layout phase; defer adding them until after Loaded or until a dispatcher callback after the layout tick.",
      "Request an explicit Invalidate after Loaded or after the canvas enters the visual tree so the bitmap is recreated with the XamlRoot scale; this may still leave the initial frame visible briefly.",
      "The reporter's application workaround refreshes Dpi during SizeChanged, but it relies on reflection against private members and is fragile across releases."
    ],
    "nextQuestions": [
      "Should the shared fix refresh Dpi at the start of OnSizeChanged, or should CreateSize derive the effective scale directly from XamlRoot when available?",
      "Does the same pre-Loaded ordering affect the shared UWP path on systems where XamlRoot is available?",
      "Can a regression test exercise the lifecycle ordering without requiring a full WinUI display test?"
    ],
    "resolution": {
      "hypothesis": "The first queued invalidation can run after layout but before Loaded, so Dpi remains 1 even though XamlRoot already exposes the actual RasterizationScale.",
      "proposals": [
        {
          "title": "Refresh XamlRoot scale before size invalidation",
          "description": "When OnSizeChanged runs and XamlRoot is available, synchronize Dpi and the brush transform from XamlRoot.RasterizationScale before queuing the paint. Avoid redundant invalidation if the size handler can enqueue the paint itself.",
          "category": "fix",
          "confidence": 0.9,
          "effort": "cost/s",
          "validated": "untested"
        },
        {
          "title": "Use the current XamlRoot scale while creating the bitmap",
          "description": "Have CreateSize use XamlRoot.RasterizationScale when available and fall back to Dpi otherwise, while ensuring the brush transform uses the same effective value.",
          "category": "fix",
          "confidence": 0.84,
          "effort": "cost/s",
          "validated": "untested"
        },
        {
          "title": "Defer first presentation until DPI initialization",
          "description": "As a defensive alternative, avoid presenting or paint only after the canvas has been loaded and XamlRoot scale initialization has completed.",
          "category": "workaround",
          "confidence": 0.72,
          "effort": "cost/s",
          "validated": "untested"
        }
      ],
      "recommendedProposal": "Refresh XamlRoot scale before size invalidation",
      "recommendedReason": "It addresses the ordering defect at the earliest lifecycle point that already precedes the queued paint, preserves the existing Loaded subscription for later root changes, and avoids relying on reflection or delaying UI content."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "needs-investigation",
      "confidence": 0.91,
      "reason": "The defect is reproducible and the stale-Dpi source path is clear, but the exact shared lifecycle fix and regression-test strategy should be confirmed before implementation.",
      "suggestedReproPlatform": "windows"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply the bug, WinUI, views, raster, reliability, and triaged labels derived from this analysis.",
        "risk": "low",
        "confidence": 0.98,
        "labels": [
          "type/bug",
          "area/SkiaSharp.Views",
          "os/Windows-WinUI",
          "backend/Raster",
          "tenet/reliability",
          "triage/triaged"
        ]
      },
      {
        "type": "link-related",
        "description": "Cross-reference related WinUI queued-render and DPI lifecycle reports.",
        "risk": "low",
        "confidence": 0.91,
        "linkedIssue": 4275
      }
    ]
  }
}
```

</details>
