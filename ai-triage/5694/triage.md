# Issue Triage Report — #5694

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-24T02:40:44Z |
| Type | type/bug (0.93 (93%)) |
| Area | area/libSkiaSharp.native (0.96 (96%)) |
| Suggested action | ready-to-fix (0.84 (84%)) |

**Issue Summary:** On Windows 11 24H2, SkiaSharp 3.119.4 renders small anti-aliased text about 10% lighter than Win32, Chrome, Edge, and other native Windows applications.

**Analysis:** The Windows native build passes several Skia compile-time flags but omits SK_GAMMA_CONTRAST, leaving Skia's default text gamma contrast at 0.5. The proposed change is a Windows-only native build configuration update to SK_GAMMA_CONTRAST=1.0; SKSurfaceProperties only carries flags and pixel geometry, so consumers cannot apply this contrast setting through the current managed API.

**Recommendations:** **ready-to-fix** — The symptom is reproducible, the affected native build configuration is identified, and the proposed one-line fix is clear; Windows native validation remains necessary.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/libSkiaSharp.native |
| Platforms | os/Windows-Classic |
| Backends | backend/Raster |
| Tenets | tenet/compatibility |
| Perf | — |
| Partner | — |

## Evidence

### Reproduction

1. On Windows, draw Customer number: at 12 px in Segoe UI with black text on #F9F9F9 using SkiaSharp.
2. Capture equivalent text from Win32 and Chrome with and without --text-contrast=0.5.
3. Compare summed pixel darkness: SkiaSharp matches Chrome at 0.5 and is lighter than Win32 and Chrome's default rendering.

**Environment:** Windows 11 24H2, 150% scaling, Segoe UI, SkiaSharp 3.119.4; issue also provides measurements from Chrome/Edge 157 and a .NET 11 Avalonia reproduction repository.

**Related issues:** #2308

**Repository links:**
- https://github.com/lloydjatkinson/skiasharp-text-contrast-reproduction — Avalonia/Win32 measurement reproduction that captures and compares text rendered by GDI, Windows Forms, Avalonia, Edge, Chrome, and SkiaSharp.

**Screenshots:**
- https://github.com/user-attachments/assets/f6991b34-8a03-41df-9f3a-6ba151d719e6 — Magnified comparison of Win32, Chrome at contrast 1.0, SkiaSharp at 0.5, and Chrome forced to 0.5.

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | medium |
| Regression claimed | False |
| Error type | wrong-output |
| Error message | Anti-aliased text is washed out relative to Win32 and current Chromium-based browsers on Windows. |
| Repro quality | complete |
| Target frameworks | net11.0 |

### Version Analysis

| Field | Value |
|-------|-------|
| Mentioned versions | 3.119.4 |
| Worked in | — |
| Broke in | — |
| Current relevance | likely |
| Relevance reason | The current native/windows/build.cake still does not define SK_GAMMA_CONTRAST, and no fix is identified in the issue or related search results. |

### Regression

| Field | Value |
|-------|-------|
| Is regression | False |
| Confidence | 0.86 (86%) |
| Reason | The report establishes a longstanding default mismatch and cites Chromium changing its own build configuration, but does not identify a SkiaSharp version that previously matched Windows. |
| Worked in version | — |
| Broke in version | — |

## Analysis

### Technical Summary

The Windows native build passes several Skia compile-time flags but omits SK_GAMMA_CONTRAST, leaving Skia's default text gamma contrast at 0.5. The proposed change is a Windows-only native build configuration update to SK_GAMMA_CONTRAST=1.0; SKSurfaceProperties only carries flags and pixel geometry, so consumers cannot apply this contrast setting through the current managed API.

### Rationale

This is a reproducible incorrect-rendering result rather than a usage question: the report includes controlled measurements, a screenshot, exact environment details, and an external reproduction. The relevant implementation surface is the Windows native build configuration, with Windows Classic and raster text rendering affected. The source confirms the build flag is absent and the managed surface-properties API has no contrast control, making ready-to-fix the most appropriate next action while retaining a Windows validation step.

### Key Signals

- "SkiaSharp 3.119.4 measures 89.8% of Win32 ink at 12 px, while Chrome and Edge at their default contrast measure 99.7%." — **issue body** (Controlled measurements support a real wrong-output compatibility issue rather than a subjective report.)
- "The report's proposed native change adds -DSK_GAMMA_CONTRAST=1.0 to native/windows/build.cake." — **issue body** (The reporter identifies a narrow, build-time fix with no managed API change.)
- "native/windows/build.cake lines 96-97 define extra_cflags without SK_GAMMA_CONTRAST." — **code investigation** (The current Windows build configuration does not apply the requested contrast tuning.)
- "SKSurfaceProperties exposes only flags and pixel geometry in the managed wrapper." — **code investigation** (Applications cannot work around the compile-time contrast default through the current surface-properties API.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `native/windows/build.cake` | 75-98 | direct | The Windows GN invocation sets the platform's extra_cflags, including SKIA_C_DLL and raster pipeline options, but does not define SK_GAMMA_CONTRAST. |
| `binding/SkiaSharp/SKSurfaceProperties.cs` | 17-70 | related | SKSurfaceProperties can configure flags and LCD pixel geometry and exposes those values, but has no text gamma or contrast property. |
| `binding/SkiaSharp/SKSurface.cs` | 100-120 | context | Raster surface creation accepts SKSurfaceProperties, confirming the available managed surface configuration path is limited to the properties wrapper described above. |
| `tests/Tests/SkiaSharp/SKSurfaceTest.cs` | 122-140 | related | Existing surface-property coverage verifies flags and pixel geometry only; it does not expose or validate a text contrast setting. |

### Workarounds

- Build libSkiaSharp for Windows locally with SK_GAMMA_CONTRAST=1.0, following the proposed native/windows/build.cake change; this is a contributor/application-native-build workaround rather than an available NuGet configuration.
- Use a different renderer or text path that already applies Windows-specific contrast tuning, if the application architecture permits it.

### Next Questions

- Does SK_GAMMA_CONTRAST=1.0 produce the desired result across both x64 and arm64 Windows native builds and all supported Windows rendering paths?
- Should Windows reference-image tests be updated or added to document the intentional raster text output change?
- Does the native build flag affect GPU-backed text paths in addition to raster surfaces?

### Resolution Proposals

**Hypothesis:** SkiaSharp's Windows native binaries retain Skia's default SK_GAMMA_CONTRAST=0.5 instead of the 1.0 value used by current Chromium-based Windows builds, causing lighter edge pixels in anti-aliased text.

1. **Set Windows SK_GAMMA_CONTRAST to 1.0** — fix, confidence 0.88 (88%), cost/xs, validated=untested
   - Add -DSK_GAMMA_CONTRAST=1.0 to the extra_cflags in native/windows/build.cake, rebuild the Windows native binaries, and compare output against the supplied Windows reproduction.
2. **Expose a managed text contrast option** — investigation, confidence 0.55 (55%), cost/m, validated=untested
   - Investigate an API-level or surface-property control only if a single compile-time Windows default is insufficient for applications that need selectable contrast behavior.

**Recommended proposal:** Set Windows SK_GAMMA_CONTRAST to 1.0

**Why:** The issue provides a narrow upstream-informed fix, the current build flag omission is confirmed in source, and a compile-time change preserves the existing public API.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | ready-to-fix |
| Confidence | 0.84 (84%) |
| Reason | The symptom is reproducible, the affected native build configuration is identified, and the proposed one-line fix is clear; Windows native validation remains necessary. |
| Suggested repro platform | windows |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.96 (96%) | Apply the bug, native library, Windows, raster, and compatibility classification labels and mark the issue triaged. | labels=type/bug, area/libSkiaSharp.native, os/Windows-Classic, backend/Raster, tenet/compatibility, triage/triaged |

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 5694,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-24T02:40:44Z",
    "currentLabels": []
  },
  "summary": "On Windows 11 24H2, SkiaSharp 3.119.4 renders small anti-aliased text about 10% lighter than Win32, Chrome, Edge, and other native Windows applications.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.93
    },
    "area": {
      "value": "area/libSkiaSharp.native",
      "confidence": 0.96
    },
    "platforms": [
      "os/Windows-Classic"
    ],
    "backends": [
      "backend/Raster"
    ],
    "tenets": [
      "tenet/compatibility"
    ]
  },
  "evidence": {
    "bugSignals": {
      "severity": "medium",
      "regressionClaimed": false,
      "errorType": "wrong-output",
      "errorMessage": "Anti-aliased text is washed out relative to Win32 and current Chromium-based browsers on Windows.",
      "reproQuality": "complete",
      "targetFrameworks": [
        "net11.0"
      ]
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "On Windows, draw Customer number: at 12 px in Segoe UI with black text on #F9F9F9 using SkiaSharp.",
        "Capture equivalent text from Win32 and Chrome with and without --text-contrast=0.5.",
        "Compare summed pixel darkness: SkiaSharp matches Chrome at 0.5 and is lighter than Win32 and Chrome's default rendering."
      ],
      "screenshots": [
        {
          "url": "https://github.com/user-attachments/assets/f6991b34-8a03-41df-9f3a-6ba151d719e6",
          "description": "Magnified comparison of Win32, Chrome at contrast 1.0, SkiaSharp at 0.5, and Chrome forced to 0.5."
        }
      ],
      "environmentDetails": "Windows 11 24H2, 150% scaling, Segoe UI, SkiaSharp 3.119.4; issue also provides measurements from Chrome/Edge 157 and a .NET 11 Avalonia reproduction repository.",
      "relatedIssues": [
        2308
      ],
      "repoLinks": [
        {
          "url": "https://github.com/lloydjatkinson/skiasharp-text-contrast-reproduction",
          "description": "Avalonia/Win32 measurement reproduction that captures and compares text rendered by GDI, Windows Forms, Avalonia, Edge, Chrome, and SkiaSharp."
        }
      ]
    },
    "versionAnalysis": {
      "mentionedVersions": [
        "3.119.4"
      ],
      "currentRelevance": "likely",
      "relevanceReason": "The current native/windows/build.cake still does not define SK_GAMMA_CONTRAST, and no fix is identified in the issue or related search results."
    },
    "regression": {
      "isRegression": false,
      "confidence": 0.86,
      "reason": "The report establishes a longstanding default mismatch and cites Chromium changing its own build configuration, but does not identify a SkiaSharp version that previously matched Windows."
    }
  },
  "analysis": {
    "summary": "The Windows native build passes several Skia compile-time flags but omits SK_GAMMA_CONTRAST, leaving Skia's default text gamma contrast at 0.5. The proposed change is a Windows-only native build configuration update to SK_GAMMA_CONTRAST=1.0; SKSurfaceProperties only carries flags and pixel geometry, so consumers cannot apply this contrast setting through the current managed API.",
    "rationale": "This is a reproducible incorrect-rendering result rather than a usage question: the report includes controlled measurements, a screenshot, exact environment details, and an external reproduction. The relevant implementation surface is the Windows native build configuration, with Windows Classic and raster text rendering affected. The source confirms the build flag is absent and the managed surface-properties API has no contrast control, making ready-to-fix the most appropriate next action while retaining a Windows validation step.",
    "keySignals": [
      {
        "text": "SkiaSharp 3.119.4 measures 89.8% of Win32 ink at 12 px, while Chrome and Edge at their default contrast measure 99.7%.",
        "source": "issue body",
        "interpretation": "Controlled measurements support a real wrong-output compatibility issue rather than a subjective report."
      },
      {
        "text": "The report's proposed native change adds -DSK_GAMMA_CONTRAST=1.0 to native/windows/build.cake.",
        "source": "issue body",
        "interpretation": "The reporter identifies a narrow, build-time fix with no managed API change."
      },
      {
        "text": "native/windows/build.cake lines 96-97 define extra_cflags without SK_GAMMA_CONTRAST.",
        "source": "code investigation",
        "interpretation": "The current Windows build configuration does not apply the requested contrast tuning."
      },
      {
        "text": "SKSurfaceProperties exposes only flags and pixel geometry in the managed wrapper.",
        "source": "code investigation",
        "interpretation": "Applications cannot work around the compile-time contrast default through the current surface-properties API."
      }
    ],
    "codeInvestigation": [
      {
        "file": "native/windows/build.cake",
        "lines": "75-98",
        "finding": "The Windows GN invocation sets the platform's extra_cflags, including SKIA_C_DLL and raster pipeline options, but does not define SK_GAMMA_CONTRAST.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKSurfaceProperties.cs",
        "lines": "17-70",
        "finding": "SKSurfaceProperties can configure flags and LCD pixel geometry and exposes those values, but has no text gamma or contrast property.",
        "relevance": "related"
      },
      {
        "file": "binding/SkiaSharp/SKSurface.cs",
        "lines": "100-120",
        "finding": "Raster surface creation accepts SKSurfaceProperties, confirming the available managed surface configuration path is limited to the properties wrapper described above.",
        "relevance": "context"
      },
      {
        "file": "tests/Tests/SkiaSharp/SKSurfaceTest.cs",
        "lines": "122-140",
        "finding": "Existing surface-property coverage verifies flags and pixel geometry only; it does not expose or validate a text contrast setting.",
        "relevance": "related"
      }
    ],
    "workarounds": [
      "Build libSkiaSharp for Windows locally with SK_GAMMA_CONTRAST=1.0, following the proposed native/windows/build.cake change; this is a contributor/application-native-build workaround rather than an available NuGet configuration.",
      "Use a different renderer or text path that already applies Windows-specific contrast tuning, if the application architecture permits it."
    ],
    "nextQuestions": [
      "Does SK_GAMMA_CONTRAST=1.0 produce the desired result across both x64 and arm64 Windows native builds and all supported Windows rendering paths?",
      "Should Windows reference-image tests be updated or added to document the intentional raster text output change?",
      "Does the native build flag affect GPU-backed text paths in addition to raster surfaces?"
    ],
    "resolution": {
      "hypothesis": "SkiaSharp's Windows native binaries retain Skia's default SK_GAMMA_CONTRAST=0.5 instead of the 1.0 value used by current Chromium-based Windows builds, causing lighter edge pixels in anti-aliased text.",
      "proposals": [
        {
          "title": "Set Windows SK_GAMMA_CONTRAST to 1.0",
          "description": "Add -DSK_GAMMA_CONTRAST=1.0 to the extra_cflags in native/windows/build.cake, rebuild the Windows native binaries, and compare output against the supplied Windows reproduction.",
          "category": "fix",
          "validated": "untested",
          "confidence": 0.88,
          "effort": "cost/xs"
        },
        {
          "title": "Expose a managed text contrast option",
          "description": "Investigate an API-level or surface-property control only if a single compile-time Windows default is insufficient for applications that need selectable contrast behavior.",
          "category": "investigation",
          "validated": "untested",
          "confidence": 0.55,
          "effort": "cost/m"
        }
      ],
      "recommendedProposal": "Set Windows SK_GAMMA_CONTRAST to 1.0",
      "recommendedReason": "The issue provides a narrow upstream-informed fix, the current build flag omission is confirmed in source, and a compile-time change preserves the existing public API."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "ready-to-fix",
      "confidence": 0.84,
      "reason": "The symptom is reproducible, the affected native build configuration is identified, and the proposed one-line fix is clear; Windows native validation remains necessary.",
      "suggestedReproPlatform": "windows"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply the bug, native library, Windows, raster, and compatibility classification labels and mark the issue triaged.",
        "risk": "low",
        "confidence": 0.96,
        "labels": [
          "type/bug",
          "area/libSkiaSharp.native",
          "os/Windows-Classic",
          "backend/Raster",
          "tenet/compatibility",
          "triage/triaged"
        ]
      }
    ]
  }
}
```

</details>
