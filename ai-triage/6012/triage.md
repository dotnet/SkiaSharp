# Issue Triage Report — #6012

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-26T02:40:24Z |
| Type | type/bug (0.98 (98%)) |
| Area | area/libSkiaSharp.native (0.89 (89%)) |
| Suggested action | needs-investigation (0.88 (88%)) |

**Issue Summary:** On iOS 27.2, a PNG processed by the .NET 11 iOS asset pipeline with OptimizePNGs enabled cannot be decoded by SkiaSharp 4.159.0, while the same asset is decoded by the operating system and opens in macOS.

**Analysis:** The managed decode path is a thin wrapper over native Skia: SKCodec.Create passes the SKData handle to sk_codec_new_from_data, and SKCodec.GetPixels returns sk_codec_get_pixels unchanged. The failure therefore points to native PNG parsing or to an iOS asset transformation producing PNG bytes that this Skia build treats as incomplete, rather than to SKGLView versus SKCanvasView. The external repro and the OS decoder discrepancy make this a credible native compatibility issue, but the exact optimized bytes and comparison against an unoptimized asset must be captured before selecting a fix.

**Recommendations:** **needs-investigation** — A credible iOS-only native decoding failure has a public reproduction, but the transformed PNG bytes and cross-platform comparison are needed before a fix can be scoped.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/libSkiaSharp.native |
| Platforms | os/iOS |
| Backends | backend/Raster |
| Tenets | tenet/compatibility, tenet/reliability |
| Perf | — |
| Partner | — |
| Current labels | type/bug |

## Evidence

### Reproduction

1. Build the linked MAUI iOS repro using the .NET 11 branch with OptimizePNGs enabled by default.
2. Load the optimized PNG through SkiaSharp in an SKGLView or SKCanvasView.
3. Create an SKCodec and call GetPixels; observe IncompleteInput and no rendered image.

**Environment:** SkiaSharp 4.159.0; .NET 11 build; macOS 27.2.1 build host; iOS 27.2 simulator and physical device; standard MAUI Image can decode the asset.

**Related issues:** #1716, #2874, #1981, #5129

**Repository links:**
- https://github.com/beeradmoore/MauiiOSSkiaSharpPngTest — Minimal MAUI iOS reproduction with .NET 10 and .NET 11 branches.
- https://github.com/dotnet/maui/issues/41760 — Related MAUI issue referenced by the reporter about the same asset-processing behavior.

**Screenshots:**
- https://github.com/user-attachments/assets/4cb581d2-246e-4f12-9a12-c1e9ed1ce612 — iOS screenshot showing the image missing from the SkiaSharp-rendered layer.

**Code snippets:**

```csharp
using (var codec = SKCodec.Create(buffer)) { Console.WriteLine(codec is null ? "Could not create codec" : $"Decode result: {codec.GetPixels(out _)}"); }
```

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | high |
| Regression claimed | True |
| Error type | missing-output |
| Error message | SKCodec.GetPixels returns IncompleteInput and the image is not displayed. |
| Repro quality | partial |
| Target frameworks | net11.0-ios |

### Version Analysis

| Field | Value |
|-------|-------|
| Mentioned versions | 4.159.0, .NET 10, .NET 11 |
| Worked in | — |
| Broke in | — |
| Current relevance | likely |
| Relevance reason | The report targets the current SkiaSharp release and the .NET 11 iOS asset pipeline; no SkiaSharp fix or closure evidence was found. |

### Regression

| Field | Value |
|-------|-------|
| Is regression | True |
| Confidence | 0.77 (77%) |
| Reason | The reporter observes the failure only in the .NET 11 branch where OptimizePNGs is enabled by default, while the .NET 10 branch does not show the failure under the described setup. This is a build-pipeline regression signal, not a confirmed SkiaSharp-version regression. |
| Worked in version | .NET 10 build |
| Broke in version | .NET 11 build |

## Analysis

### Technical Summary

The managed decode path is a thin wrapper over native Skia: SKCodec.Create passes the SKData handle to sk_codec_new_from_data, and SKCodec.GetPixels returns sk_codec_get_pixels unchanged. The failure therefore points to native PNG parsing or to an iOS asset transformation producing PNG bytes that this Skia build treats as incomplete, rather than to SKGLView versus SKCanvasView. The external repro and the OS decoder discrepancy make this a credible native compatibility issue, but the exact optimized bytes and comparison against an unoptimized asset must be captured before selecting a fix.

### Rationale

The report describes objectively missing rendered output and a concrete native codec result, so it is a bug rather than a question. The issue is iOS-specific and crosses the native codec boundary; Raster is the relevant backend because both CPU and GPU view tests reportedly show the same behavior. The repro is partial because the repository and transformed PNG were not inspected here and no SkiaSharp last-known-good version is supplied. Existing PNG-decoding reports are related but do not establish a duplicate, so the recommended action is investigation.

### Key Signals

- "Decode result: IncompleteInput" — **issue body** (Native codec accepts the input path but reports incomplete PNG data during pixel decode.)
- "The image can be decoded by the OS and opened in macOS" — **issue body** (The asset is not universally unreadable; decoder tolerance or platform-specific asset processing is implicated.)
- "The .NET 11 branch has OptimizePNGs true by default, while the .NET 10 branch does not reproduce the issue as described" — **issue body** (Strong signal that the iOS build-time PNG transformation is part of the regression boundary.)
- "SKCodec.Create delegates to sk_codec_new_from_data and GetPixels delegates to sk_codec_get_pixels" — **binding/SkiaSharp/SKCodec.cs** (No managed PNG-specific logic was found in the binding path.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `binding/SkiaSharp/SKCodec.cs` | 277-304 | direct | SKCodec.GetPixels validates only the destination pointer and forwards image info, pixel memory, row bytes, and options directly to SkiaApi.sk_codec_get_pixels; the native result is returned unchanged. |
| `binding/SkiaSharp/SKCodec.cs` | 543-554 | direct | SKCodec.Create(SKData) forwards the data handle to SkiaApi.sk_codec_new_from_data and returns null when the native handle is zero. |
| `binding/SkiaSharp/SKBitmap.cs` | 734-748 | related | SKBitmap.Decode treats Success and IncompleteInput as usable decode results, so the reported IncompleteInput result is not converted into a managed exception and can yield an incomplete or unusable image. |

### Workarounds

- Disable OptimizePNGs for the affected .NET 11 iOS build so the original PNG bytes are embedded.
- Keep the asset on a path that is not processed by the iOS PNG optimizer, such as the raw asset path used by the repro, until the optimized PNG is shown to be accepted by SkiaSharp.

### Next Questions

- Does disabling OptimizePNGs make the exact same asset decode through SkiaSharp on .NET 11 iOS?
- What are the byte-level differences and PNG chunk layout before and after the iOS optimization step?
- Does the optimized asset fail with the same SkiaSharp native build on macOS, Android, or a standalone current Skia PNG decoder?
- Is the failure fixed by a newer SkiaSharp release or by updating the upstream Skia PNG dependency?

### Resolution Proposals

**Hypothesis:** The .NET 11 iOS asset optimizer emits a PNG variant or stream layout that the iOS libSkiaSharp PNG codec in 4.159.0 reports as incomplete, despite Apple decoders accepting it.

1. **Capture and compare optimized PNG bytes** — investigation, confidence 0.93 (93%), cost/s, validated=untested
   - Use the linked repro to preserve the original and optimized PNGs, compare their chunk streams and lengths, and test both through SKCodec on iOS and another platform. This distinguishes an invalid/truncated asset from an iOS-native codec regression.
2. **Disable OptimizePNGs as an interim workaround** — workaround, confidence 0.78 (78%), cost/xs, validated=untested
   - Turn off the .NET 11 iOS PNG optimization for assets consumed by SkiaSharp, or place those assets in an unoptimized raw asset path. This should preserve the original PNG encoding while a native fix is investigated.
3. **Fix native PNG compatibility after isolating the byte difference** — fix, confidence 0.68 (68%), cost/m, validated=untested
   - If the optimized PNG is valid and the failure is reproducible only with the iOS libSkiaSharp binary, update or patch the native PNG decoder and add a regression test using the optimized asset.

**Recommended proposal:** Capture and compare optimized PNG bytes

**Why:** The current evidence cannot distinguish an optimizer-produced truncated/nonstandard stream from a native decoder compatibility bug; byte-level comparison and cross-platform testing will identify the correct owner and prevent an ineffective binding change.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | needs-investigation |
| Confidence | 0.88 (88%) |
| Reason | A credible iOS-only native decoding failure has a public reproduction, but the transformed PNG bytes and cross-platform comparison are needed before a fix can be scoped. |
| Suggested repro platform | macos |

### Missing Info

- The optimized PNG file or a reproducible byte dump of the original and processed assets.
- The exact OptimizePNGs setting and whether disabling it makes SkiaSharp decode the asset on .NET 11.
- A SkiaSharp version comparison using the same .NET 11 repro.

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.96 (96%) | Apply the bug, native codec, iOS, raster, compatibility, reliability, and triaged labels. | labels=type/bug, area/libSkiaSharp.native, os/iOS, backend/Raster, tenet/compatibility, tenet/reliability, triage/triaged |
| add-comment | medium | 0.88 (88%) | Ask the reporter to compare the original and optimized PNG bytes and confirm whether disabling OptimizePNGs is an effective workaround. | — |

**Comment draft for `add-comment`:**

```markdown
The managed SKCodec path forwards PNG decoding directly to native Skia, so this appears to be either an optimized PNG variant that Skia treats as incomplete or an iOS native codec compatibility issue. Please confirm whether disabling OptimizePNGs makes the same .NET 11 asset decode, and attach the original and optimized PNGs (or their byte/chunk differences) so the native decoder behavior can be compared.
```

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 6012,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-26T02:40:24Z",
    "currentLabels": [
      "type/bug"
    ]
  },
  "summary": "On iOS 27.2, a PNG processed by the .NET 11 iOS asset pipeline with OptimizePNGs enabled cannot be decoded by SkiaSharp 4.159.0, while the same asset is decoded by the operating system and opens in macOS.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.98
    },
    "area": {
      "value": "area/libSkiaSharp.native",
      "confidence": 0.89
    },
    "platforms": [
      "os/iOS"
    ],
    "backends": [
      "backend/Raster"
    ],
    "tenets": [
      "tenet/compatibility",
      "tenet/reliability"
    ]
  },
  "evidence": {
    "bugSignals": {
      "severity": "high",
      "regressionClaimed": true,
      "errorType": "missing-output",
      "errorMessage": "SKCodec.GetPixels returns IncompleteInput and the image is not displayed.",
      "reproQuality": "partial",
      "targetFrameworks": [
        "net11.0-ios"
      ]
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "Build the linked MAUI iOS repro using the .NET 11 branch with OptimizePNGs enabled by default.",
        "Load the optimized PNG through SkiaSharp in an SKGLView or SKCanvasView.",
        "Create an SKCodec and call GetPixels; observe IncompleteInput and no rendered image."
      ],
      "codeSnippets": [
        "using (var codec = SKCodec.Create(buffer)) { Console.WriteLine(codec is null ? \"Could not create codec\" : $\"Decode result: {codec.GetPixels(out _)}\"); }"
      ],
      "screenshots": [
        {
          "url": "https://github.com/user-attachments/assets/4cb581d2-246e-4f12-9a12-c1e9ed1ce612",
          "description": "iOS screenshot showing the image missing from the SkiaSharp-rendered layer."
        }
      ],
      "environmentDetails": "SkiaSharp 4.159.0; .NET 11 build; macOS 27.2.1 build host; iOS 27.2 simulator and physical device; standard MAUI Image can decode the asset.",
      "relatedIssues": [
        1716,
        2874,
        1981,
        5129
      ],
      "repoLinks": [
        {
          "url": "https://github.com/beeradmoore/MauiiOSSkiaSharpPngTest",
          "description": "Minimal MAUI iOS reproduction with .NET 10 and .NET 11 branches."
        },
        {
          "url": "https://github.com/dotnet/maui/issues/41760",
          "description": "Related MAUI issue referenced by the reporter about the same asset-processing behavior."
        }
      ]
    },
    "versionAnalysis": {
      "mentionedVersions": [
        "4.159.0",
        ".NET 10",
        ".NET 11"
      ],
      "currentRelevance": "likely",
      "relevanceReason": "The report targets the current SkiaSharp release and the .NET 11 iOS asset pipeline; no SkiaSharp fix or closure evidence was found."
    },
    "regression": {
      "isRegression": true,
      "confidence": 0.77,
      "reason": "The reporter observes the failure only in the .NET 11 branch where OptimizePNGs is enabled by default, while the .NET 10 branch does not show the failure under the described setup. This is a build-pipeline regression signal, not a confirmed SkiaSharp-version regression.",
      "workedInVersion": ".NET 10 build",
      "brokeInVersion": ".NET 11 build"
    }
  },
  "analysis": {
    "summary": "The managed decode path is a thin wrapper over native Skia: SKCodec.Create passes the SKData handle to sk_codec_new_from_data, and SKCodec.GetPixels returns sk_codec_get_pixels unchanged. The failure therefore points to native PNG parsing or to an iOS asset transformation producing PNG bytes that this Skia build treats as incomplete, rather than to SKGLView versus SKCanvasView. The external repro and the OS decoder discrepancy make this a credible native compatibility issue, but the exact optimized bytes and comparison against an unoptimized asset must be captured before selecting a fix.",
    "rationale": "The report describes objectively missing rendered output and a concrete native codec result, so it is a bug rather than a question. The issue is iOS-specific and crosses the native codec boundary; Raster is the relevant backend because both CPU and GPU view tests reportedly show the same behavior. The repro is partial because the repository and transformed PNG were not inspected here and no SkiaSharp last-known-good version is supplied. Existing PNG-decoding reports are related but do not establish a duplicate, so the recommended action is investigation.",
    "keySignals": [
      {
        "text": "Decode result: IncompleteInput",
        "source": "issue body",
        "interpretation": "Native codec accepts the input path but reports incomplete PNG data during pixel decode."
      },
      {
        "text": "The image can be decoded by the OS and opened in macOS",
        "source": "issue body",
        "interpretation": "The asset is not universally unreadable; decoder tolerance or platform-specific asset processing is implicated."
      },
      {
        "text": "The .NET 11 branch has OptimizePNGs true by default, while the .NET 10 branch does not reproduce the issue as described",
        "source": "issue body",
        "interpretation": "Strong signal that the iOS build-time PNG transformation is part of the regression boundary."
      },
      {
        "text": "SKCodec.Create delegates to sk_codec_new_from_data and GetPixels delegates to sk_codec_get_pixels",
        "source": "binding/SkiaSharp/SKCodec.cs",
        "interpretation": "No managed PNG-specific logic was found in the binding path."
      }
    ],
    "codeInvestigation": [
      {
        "file": "binding/SkiaSharp/SKCodec.cs",
        "lines": "277-304",
        "finding": "SKCodec.GetPixels validates only the destination pointer and forwards image info, pixel memory, row bytes, and options directly to SkiaApi.sk_codec_get_pixels; the native result is returned unchanged.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKCodec.cs",
        "lines": "543-554",
        "finding": "SKCodec.Create(SKData) forwards the data handle to SkiaApi.sk_codec_new_from_data and returns null when the native handle is zero.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKBitmap.cs",
        "lines": "734-748",
        "finding": "SKBitmap.Decode treats Success and IncompleteInput as usable decode results, so the reported IncompleteInput result is not converted into a managed exception and can yield an incomplete or unusable image.",
        "relevance": "related"
      }
    ],
    "workarounds": [
      "Disable OptimizePNGs for the affected .NET 11 iOS build so the original PNG bytes are embedded.",
      "Keep the asset on a path that is not processed by the iOS PNG optimizer, such as the raw asset path used by the repro, until the optimized PNG is shown to be accepted by SkiaSharp."
    ],
    "nextQuestions": [
      "Does disabling OptimizePNGs make the exact same asset decode through SkiaSharp on .NET 11 iOS?",
      "What are the byte-level differences and PNG chunk layout before and after the iOS optimization step?",
      "Does the optimized asset fail with the same SkiaSharp native build on macOS, Android, or a standalone current Skia PNG decoder?",
      "Is the failure fixed by a newer SkiaSharp release or by updating the upstream Skia PNG dependency?"
    ],
    "resolution": {
      "hypothesis": "The .NET 11 iOS asset optimizer emits a PNG variant or stream layout that the iOS libSkiaSharp PNG codec in 4.159.0 reports as incomplete, despite Apple decoders accepting it.",
      "proposals": [
        {
          "title": "Capture and compare optimized PNG bytes",
          "description": "Use the linked repro to preserve the original and optimized PNGs, compare their chunk streams and lengths, and test both through SKCodec on iOS and another platform. This distinguishes an invalid/truncated asset from an iOS-native codec regression.",
          "category": "investigation",
          "validated": "untested",
          "confidence": 0.93,
          "effort": "cost/s"
        },
        {
          "title": "Disable OptimizePNGs as an interim workaround",
          "description": "Turn off the .NET 11 iOS PNG optimization for assets consumed by SkiaSharp, or place those assets in an unoptimized raw asset path. This should preserve the original PNG encoding while a native fix is investigated.",
          "category": "workaround",
          "validated": "untested",
          "confidence": 0.78,
          "effort": "cost/xs"
        },
        {
          "title": "Fix native PNG compatibility after isolating the byte difference",
          "description": "If the optimized PNG is valid and the failure is reproducible only with the iOS libSkiaSharp binary, update or patch the native PNG decoder and add a regression test using the optimized asset.",
          "category": "fix",
          "validated": "untested",
          "confidence": 0.68,
          "effort": "cost/m"
        }
      ],
      "recommendedProposal": "Capture and compare optimized PNG bytes",
      "recommendedReason": "The current evidence cannot distinguish an optimizer-produced truncated/nonstandard stream from a native decoder compatibility bug; byte-level comparison and cross-platform testing will identify the correct owner and prevent an ineffective binding change."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "needs-investigation",
      "confidence": 0.88,
      "reason": "A credible iOS-only native decoding failure has a public reproduction, but the transformed PNG bytes and cross-platform comparison are needed before a fix can be scoped.",
      "suggestedReproPlatform": "macos"
    },
    "missingInfo": [
      "The optimized PNG file or a reproducible byte dump of the original and processed assets.",
      "The exact OptimizePNGs setting and whether disabling it makes SkiaSharp decode the asset on .NET 11.",
      "A SkiaSharp version comparison using the same .NET 11 repro."
    ],
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply the bug, native codec, iOS, raster, compatibility, reliability, and triaged labels.",
        "risk": "low",
        "confidence": 0.96,
        "labels": [
          "type/bug",
          "area/libSkiaSharp.native",
          "os/iOS",
          "backend/Raster",
          "tenet/compatibility",
          "tenet/reliability",
          "triage/triaged"
        ]
      },
      {
        "type": "add-comment",
        "description": "Ask the reporter to compare the original and optimized PNG bytes and confirm whether disabling OptimizePNGs is an effective workaround.",
        "risk": "medium",
        "confidence": 0.88,
        "comment": "The managed SKCodec path forwards PNG decoding directly to native Skia, so this appears to be either an optimized PNG variant that Skia treats as incomplete or an iOS native codec compatibility issue. Please confirm whether disabling OptimizePNGs makes the same .NET 11 asset decode, and attach the original and optimized PNGs (or their byte/chunk differences) so the native decoder behavior can be compared."
      }
    ]
  }
}
```

</details>
