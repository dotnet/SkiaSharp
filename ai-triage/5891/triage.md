# Issue Triage Report — #5891

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-25T02:40:31Z |
| Type | type/bug (0.98 (98%)) |
| Area | area/SkiaSharp (0.98 (98%)) |
| Suggested action | needs-investigation (0.94 (94%)) |

**Issue Summary:** On macOS, SKFont.Embolden does not visibly thicken small text when the default normal hinting is enabled, although it works when hinting is disabled.

**Analysis:** The reported output is incorrect on macOS for a supported SKFont setting. The managed API forwards Embolden and Hinting to native Skia, so the likely fault is in the macOS/CoreText rasterization path where hinted regular glyph dilation cancels or masks algorithmic emboldening.

**Recommendations:** **needs-investigation** — The issue has a complete repro and clear wrong-output signal, but the native macOS cause and compatible fix still need confirmation.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/SkiaSharp |
| Platforms | os/macOS |
| Backends | backend/Raster |
| Tenets | tenet/compatibility |
| Perf | — |
| Partner | — |

## Evidence

### Reproduction

1. On macOS, load a regular typeface and create an SKFont at a small size with the default SKFontHinting.Normal setting.
2. Render the same text with Embolden false and true and compare the rendered alpha/ink totals.
3. Repeat with Hinting = SKFontHinting.None as a control.

**Environment:** SkiaSharp 4.153.1 on macOS 26.5.1 arm64; issue reports normal hinting ratio 0.991 versus 1.503 with hinting disabled, and expects normal hinting to embolden similarly.

**Repository links:**
- https://github.com/dotnet/SkiaSharp/issues/5891 — Original issue with a complete C# repro and measured output.
- https://github.com/dotnet/SkiaSharp/issues/2687 — Related open macOS font behavior issue.
- https://github.com/dotnet/SkiaSharp/issues/1582 — Related open macOS typeface metadata issue.

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | medium |
| Regression claimed | False |
| Error type | wrong-output |
| Error message | — |
| Repro quality | complete |
| Target frameworks | — |

### Version Analysis

| Field | Value |
|-------|-------|
| Mentioned versions | 4.153.1 |
| Worked in | — |
| Broke in | — |
| Current relevance | likely |
| Relevance reason | The current managed SKFont wrapper still forwards Embolden and Hinting directly to native sk_font APIs; no managed workaround or platform-specific correction is present in the inspected source. |

## Analysis

### Technical Summary

The reported output is incorrect on macOS for a supported SKFont setting. The managed API forwards Embolden and Hinting to native Skia, so the likely fault is in the macOS/CoreText rasterization path where hinted regular glyph dilation cancels or masks algorithmic emboldening.

### Rationale

The issue includes a complete, deterministic repro, a control condition, expected and actual quantitative results, and a specific platform/version. SKFont.Embolden is an existing API rather than a missing feature, and the managed wrapper contains no platform branching that could explain the macOS-only behavior; investigation should continue in the native macOS font backend.

### Key Signals

- "Normal 0.991, None 1.503" — **issue body** (Emboldening has essentially no effect with normal hinting but has a strong effect when hinting is disabled.)
- "SkiaSharp 4.153.1, macOS 26.5.1 (arm64)" — **issue body** (The platform and package version are sufficiently specified for targeted reproduction.)
- "Looks like the CoreText port dilates hinted regular glyphs while fake bold is rasterized from the path without that dilation, so the two cancel out." — **issue body** (Reporter provides a plausible native rasterization hypothesis, but it still requires confirmation against Skia's macOS implementation.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `binding/SkiaSharp/SKFont.cs` | 110-125 | direct | The public Embolden property calls sk_font_is_embolden and sk_font_set_embolden without managed platform-specific behavior. |
| `binding/SkiaSharp/SKFont.cs` | 143-157 | direct | The public Hinting property calls sk_font_get_hinting and sk_font_set_hinting directly, confirming that the reported default-versus-None difference is controlled by native Skia rather than a C# rendering branch. |
| `binding/SkiaSharp/Generated/SkiaApi_include_c_sk_font_h.generated.cs` | 45-105 | related | The generated interop surface declares native sk_font hinting accessors and the managed wrapper uses those APIs; no macOS-specific managed implementation exists in this layer. |
| `tests/Tests/SkiaSharp/SKFontTest.cs` | 1-180 | context | The existing SKFont tests cover glyph and text operations but do not contain a cross-hinting embolden rendering regression test like the issue's repro. |

### Workarounds

- Set font.Hinting = SKFontHinting.None when algorithmic emboldening must visibly thicken small macOS text; this is the control condition reported to work.
- Use a genuinely bold typeface (for example, obtain a bold face from SKFontManager or load a bold font file) instead of relying on algorithmic emboldening when preserving normal hinting is required.

### Next Questions

- Does the same behavior reproduce with current Skia upstream and on Intel macOS, or is it specific to Apple Silicon/macOS 26?
- Which CoreText/SkTypeface implementation applies the hinted dilation, and should fake bold be applied before or after that adjustment?
- Does using SKPaint text APIs versus SKFont text APIs produce the same result?

### Resolution Proposals

**Hypothesis:** The macOS CoreText font backend applies hinting adjustments to regular glyphs but does not combine those adjustments correctly with Skia's algorithmic embolden path, causing normal-hinting output to match or nearly match regular text.

1. **Investigate and correct native macOS embolden ordering** — fix, confidence 0.78 (78%), cost/m, validated=untested
   - Reproduce the issue in the native macOS/CoreText backend, then ensure algorithmic emboldening is applied consistently with hinting so Embolden remains visually effective at small sizes.
2. **Add a macOS rendering regression test** — investigation, confidence 0.88 (88%), cost/s, validated=untested
   - Add a platform-scoped test based on the reporter's ink-ratio comparison so future native updates detect when Embolden stops affecting normally hinted text.

**Recommended proposal:** Investigate and correct native macOS embolden ordering

**Why:** The managed wrapper is a direct pass-through and the defect is a platform-specific rendering result, so the root cause and durable fix are most likely in the native macOS font backend.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | needs-investigation |
| Confidence | 0.94 (94%) |
| Reason | The issue has a complete repro and clear wrong-output signal, but the native macOS cause and compatible fix still need confirmation. |
| Suggested repro platform | macos |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.98 (98%) | Apply bug, SkiaSharp, macOS, raster, and compatibility labels. | labels=type/bug, area/SkiaSharp, os/macOS, backend/Raster, tenet/compatibility |
| add-comment | medium | 0.88 (88%) | Share the native-backend investigation direction and the currently confirmed hinting-none workaround for maintainer review. | — |

**Comment draft for `add-comment`:**

```markdown
The supplied repro confirms a macOS-only wrong-output issue: algorithmic emboldening has almost no effect with normal hinting but works with `SKFontHinting.None`. The managed `SKFont` wrapper forwards both settings directly to native Skia, so the next investigation should target the macOS/CoreText rasterization path. As a workaround, use `Hinting = SKFontHinting.None` or a genuinely bold typeface when normal hinting is required.
```

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 5891,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-25T02:40:31Z",
    "currentLabels": []
  },
  "summary": "On macOS, SKFont.Embolden does not visibly thicken small text when the default normal hinting is enabled, although it works when hinting is disabled.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.98
    },
    "area": {
      "value": "area/SkiaSharp",
      "confidence": 0.98
    },
    "platforms": [
      "os/macOS"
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
      "reproQuality": "complete",
      "targetFrameworks": []
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "On macOS, load a regular typeface and create an SKFont at a small size with the default SKFontHinting.Normal setting.",
        "Render the same text with Embolden false and true and compare the rendered alpha/ink totals.",
        "Repeat with Hinting = SKFontHinting.None as a control."
      ],
      "environmentDetails": "SkiaSharp 4.153.1 on macOS 26.5.1 arm64; issue reports normal hinting ratio 0.991 versus 1.503 with hinting disabled, and expects normal hinting to embolden similarly.",
      "repoLinks": [
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/5891",
          "description": "Original issue with a complete C# repro and measured output."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/2687",
          "description": "Related open macOS font behavior issue."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/issues/1582",
          "description": "Related open macOS typeface metadata issue."
        }
      ]
    },
    "versionAnalysis": {
      "mentionedVersions": [
        "4.153.1"
      ],
      "currentRelevance": "likely",
      "relevanceReason": "The current managed SKFont wrapper still forwards Embolden and Hinting directly to native sk_font APIs; no managed workaround or platform-specific correction is present in the inspected source."
    }
  },
  "analysis": {
    "summary": "The reported output is incorrect on macOS for a supported SKFont setting. The managed API forwards Embolden and Hinting to native Skia, so the likely fault is in the macOS/CoreText rasterization path where hinted regular glyph dilation cancels or masks algorithmic emboldening.",
    "rationale": "The issue includes a complete, deterministic repro, a control condition, expected and actual quantitative results, and a specific platform/version. SKFont.Embolden is an existing API rather than a missing feature, and the managed wrapper contains no platform branching that could explain the macOS-only behavior; investigation should continue in the native macOS font backend.",
    "keySignals": [
      {
        "text": "Normal 0.991, None 1.503",
        "source": "issue body",
        "interpretation": "Emboldening has essentially no effect with normal hinting but has a strong effect when hinting is disabled."
      },
      {
        "text": "SkiaSharp 4.153.1, macOS 26.5.1 (arm64)",
        "source": "issue body",
        "interpretation": "The platform and package version are sufficiently specified for targeted reproduction."
      },
      {
        "text": "Looks like the CoreText port dilates hinted regular glyphs while fake bold is rasterized from the path without that dilation, so the two cancel out.",
        "source": "issue body",
        "interpretation": "Reporter provides a plausible native rasterization hypothesis, but it still requires confirmation against Skia's macOS implementation."
      }
    ],
    "codeInvestigation": [
      {
        "file": "binding/SkiaSharp/SKFont.cs",
        "lines": "110-125",
        "finding": "The public Embolden property calls sk_font_is_embolden and sk_font_set_embolden without managed platform-specific behavior.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKFont.cs",
        "lines": "143-157",
        "finding": "The public Hinting property calls sk_font_get_hinting and sk_font_set_hinting directly, confirming that the reported default-versus-None difference is controlled by native Skia rather than a C# rendering branch.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/Generated/SkiaApi_include_c_sk_font_h.generated.cs",
        "lines": "45-105",
        "finding": "The generated interop surface declares native sk_font hinting accessors and the managed wrapper uses those APIs; no macOS-specific managed implementation exists in this layer.",
        "relevance": "related"
      },
      {
        "file": "tests/Tests/SkiaSharp/SKFontTest.cs",
        "lines": "1-180",
        "finding": "The existing SKFont tests cover glyph and text operations but do not contain a cross-hinting embolden rendering regression test like the issue's repro.",
        "relevance": "context"
      }
    ],
    "workarounds": [
      "Set font.Hinting = SKFontHinting.None when algorithmic emboldening must visibly thicken small macOS text; this is the control condition reported to work.",
      "Use a genuinely bold typeface (for example, obtain a bold face from SKFontManager or load a bold font file) instead of relying on algorithmic emboldening when preserving normal hinting is required."
    ],
    "nextQuestions": [
      "Does the same behavior reproduce with current Skia upstream and on Intel macOS, or is it specific to Apple Silicon/macOS 26?",
      "Which CoreText/SkTypeface implementation applies the hinted dilation, and should fake bold be applied before or after that adjustment?",
      "Does using SKPaint text APIs versus SKFont text APIs produce the same result?"
    ],
    "resolution": {
      "hypothesis": "The macOS CoreText font backend applies hinting adjustments to regular glyphs but does not combine those adjustments correctly with Skia's algorithmic embolden path, causing normal-hinting output to match or nearly match regular text.",
      "proposals": [
        {
          "title": "Investigate and correct native macOS embolden ordering",
          "description": "Reproduce the issue in the native macOS/CoreText backend, then ensure algorithmic emboldening is applied consistently with hinting so Embolden remains visually effective at small sizes.",
          "category": "fix",
          "confidence": 0.78,
          "effort": "cost/m",
          "validated": "untested"
        },
        {
          "title": "Add a macOS rendering regression test",
          "description": "Add a platform-scoped test based on the reporter's ink-ratio comparison so future native updates detect when Embolden stops affecting normally hinted text.",
          "category": "investigation",
          "confidence": 0.88,
          "effort": "cost/s",
          "validated": "untested"
        }
      ],
      "recommendedProposal": "Investigate and correct native macOS embolden ordering",
      "recommendedReason": "The managed wrapper is a direct pass-through and the defect is a platform-specific rendering result, so the root cause and durable fix are most likely in the native macOS font backend."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "needs-investigation",
      "confidence": 0.94,
      "reason": "The issue has a complete repro and clear wrong-output signal, but the native macOS cause and compatible fix still need confirmation.",
      "suggestedReproPlatform": "macos"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply bug, SkiaSharp, macOS, raster, and compatibility labels.",
        "risk": "low",
        "confidence": 0.98,
        "labels": [
          "type/bug",
          "area/SkiaSharp",
          "os/macOS",
          "backend/Raster",
          "tenet/compatibility"
        ]
      },
      {
        "type": "add-comment",
        "description": "Share the native-backend investigation direction and the currently confirmed hinting-none workaround for maintainer review.",
        "risk": "medium",
        "confidence": 0.88,
        "comment": "The supplied repro confirms a macOS-only wrong-output issue: algorithmic emboldening has almost no effect with normal hinting but works with `SKFontHinting.None`. The managed `SKFont` wrapper forwards both settings directly to native Skia, so the next investigation should target the macOS/CoreText rasterization path. As a workaround, use `Hinting = SKFontHinting.None` or a genuinely bold typeface when normal hinting is required."
      }
    ]
  }
}
```

</details>
