# Issue Triage Report — #5983

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-20T02:40:14Z |
| Type | type/bug (0.99 (99%)) |
| Area | area/SkiaSharp (0.99 (99%)) |
| Suggested action | ready-to-fix (0.98 (98%)) |

**Issue Summary:** The issue reports that process-wide SkiaSharp singleton wrappers can be invalidated by internal disposal even though public disposal is protected, causing native singleton handles to be released and later cached access to use an invalid wrapper.

**Analysis:** Singleton accessors such as SKFontManager.Default use a dispose-protected wrapper that only makes public Dispose() a no-op. SKNativeObject.DisposeInternal() deliberately ignores IgnorePublicDispose, calls the cleanup body, and zeroes Handle; finalization follows the same internal teardown behavior. HandleDictionary then deregisters or replaces the wrapper, while the accessor's static cache can continue returning the invalid object. The root fix is to make process-wide singleton registration immune to public disposal, internal ownership teardown, and finalization.

**Recommendations:** **ready-to-fix** — The root cause is identified in the shared managed disposal path and an open draft PR contains a tested fix, but the issue is not fixed in a merged release.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/bug |
| Area | area/SkiaSharp |
| Platforms | — |
| Backends | — |
| Tenets | tenet/performance, tenet/reliability |
| Perf | perf/memory-leak |
| Partner | — |
| Current labels | tenet/performance, partner/agentic-workflows, perf/memory-leak |

## Evidence

### Reproduction

1. Access SKFontManager.Default as a process-wide singleton.
2. Invoke the internal disposal path used by ownership teardown or finalization.
3. Access SKFontManager.Default again and observe that the cached wrapper handle has been invalidated on the unfixed code path.

**Environment:** Managed C# binding; the generated workflow report states the focused singleton regression test failed before the fix and passed after it. The isolated singleton project passed 2/2 after the fix, and the broader singleton tests passed 13/13.

**Related issues:** #5984

**Repository links:**
- https://github.com/dotnet/SkiaSharp/pull/5984 — Draft managed fix proposing an immortal-singleton registration path; it references and fixes #5983 but is not merged.

### Bug Signals

| Field | Value |
|-------|-------|
| Severity | high |
| Regression claimed | False |
| Error type | memory-leak |
| Error message | Internal disposal can zero the cached singleton wrapper handle and release the native singleton resource. |
| Repro quality | complete |
| Target frameworks | net11.0 |

### Fix Status

| Field | Value |
|-------|-------|
| Likely fixed | False |
| Confidence | 0.98 (98%) |
| Reason | The proposed fix is in open draft PR #5984 and has not shipped to the repository branch, so the issue remains actionable despite the fix being demonstrated in the PR workflow. |
| Related PRs | #5984 |
| Related commits | — |
| Fixed in version | — |

## Analysis

### Technical Summary

Singleton accessors such as SKFontManager.Default use a dispose-protected wrapper that only makes public Dispose() a no-op. SKNativeObject.DisposeInternal() deliberately ignores IgnorePublicDispose, calls the cleanup body, and zeroes Handle; finalization follows the same internal teardown behavior. HandleDictionary then deregisters or replaces the wrapper, while the accessor's static cache can continue returning the invalid object. The root fix is to make process-wide singleton registration immune to public disposal, internal ownership teardown, and finalization.

### Rationale

The issue contains a concrete lifecycle failure and a focused regression test result, so it is a real type/bug rather than a question or enhancement. The affected implementation is in the core managed binding, and the leak is a process-wide native-resource ownership problem with reliability impact. No reporter version or platform regression is claimed. The open draft PR demonstrates a clear fix path but does not justify close-as-fixed until merged and shipped.

### Key Signals

- "Process-wide singleton wrappers were routed through GetDisposeProtectedObject, which only suppresses public Dispose()." — **issue body** (The protection boundary is narrower than the lifecycle paths that can tear down native resources.)
- "SKFontManager.Default is created through GetDisposeProtectedObject." — **binding/SkiaSharp/SKFontManager.cs:34-37** (The reported singleton path uses the shared dispose-protection mechanism.)
- "DisposeInternal() ignores IgnorePublicDispose, calls Dispose(true), and the cleanup body sets Handle to IntPtr.Zero." — **binding/SkiaSharp/SKObject.cs:431-442 and 345-365** (Internal teardown can invalidate a dispose-protected singleton.)
- "The focused internal-disposal regression test failed on the pre-fix tree and passed after the fix." — **issue body and pull request #5984** (The defect is empirically reproducible and the proposed correction has direct test coverage.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `binding/SkiaSharp/SKFontManager.cs` | 34-37 | direct | SKFontManager.Default caches the process-wide wrapper and creates it through GetDisposeProtectedObject. |
| `binding/SkiaSharp/SKObject.cs` | 289-317 | direct | IgnorePublicDispose is documented and implemented as a public-dispose guard only; the comments explicitly state that finalization and DisposeInternal still tear down the wrapper. |
| `binding/SkiaSharp/SKObject.cs` | 345-365 | direct | The cleanup body releases the native object when owned and then sets Handle to IntPtr.Zero. |
| `binding/SkiaSharp/SKObject.cs` | 431-442 | direct | DisposeInternal claims disposal without checking IgnorePublicDispose and invokes the cleanup body. |
| `binding/SkiaSharp/HandleDictionary.cs` | 72-80 and 191-193 | related | Dispose-protected wrappers are registered in the handle dictionary, while replacement disposal uses DisposeInternal, connecting ownership replacement to the invalidation path. |
| `tests/Tests/SkiaSharp/SKSingletonInitTest.cs` | 15-141 | related | Singleton tests verify identity, public-disposal protection, and that singleton handles remain valid; the test suite covers the affected shared registration behavior. |

### Workarounds

- There is no practical user-level workaround because the failing path is internal ownership teardown or finalization; use a build containing the merged singleton-lifetime fix when available.

### Next Questions

- Confirm that the final merged fix covers every singleton accessor using the shared registration path, not only SKFontManager.Default.
- Verify the full unfiltered test suite after the fix in an environment with the required system fonts and Vulkan capabilities.

### Resolution Proposals

**Hypothesis:** The singleton cache keeps a managed wrapper alive, but internal disposal and finalization ignore the public-disposal protection flag, release the native singleton, and leave the cache pointing at an invalid wrapper.

1. **Make process-wide singleton wrappers immune to all teardown paths** — fix, confidence 0.98 (98%), cost/s, validated=yes
   - Adopt the dedicated immortal-singleton registration approach proposed in draft PR #5984 so singleton wrappers cannot be destroyed by public disposal, internal ownership teardown, or finalization. Preserve existing public signatures and add regression coverage for internal disposal.

**Recommended proposal:** Make process-wide singleton wrappers immune to all teardown paths

**Why:** The draft PR identifies the shared lifecycle boundary, demonstrates a focused red-to-green regression test, preserves ABI, and covers the broader singleton registration path.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | ready-to-fix |
| Confidence | 0.98 (98%) |
| Reason | The root cause is identified in the shared managed disposal path and an open draft PR contains a tested fix, but the issue is not fixed in a merged release. |
| Suggested repro platform | linux |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.99 (99%) | Apply bug, core SkiaSharp, reliability, performance, memory-leak, and triaged labels. | labels=type/bug, area/SkiaSharp, tenet/performance, tenet/reliability, perf/memory-leak, triage/triaged |
| link-related | low | 0.99 (99%) | Link the open draft fix PR for maintainer follow-through. | linkedIssue=#5984 |

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 5983,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-20T02:40:14Z",
    "currentLabels": [
      "tenet/performance",
      "partner/agentic-workflows",
      "perf/memory-leak"
    ]
  },
  "summary": "The issue reports that process-wide SkiaSharp singleton wrappers can be invalidated by internal disposal even though public disposal is protected, causing native singleton handles to be released and later cached access to use an invalid wrapper.",
  "classification": {
    "type": {
      "value": "type/bug",
      "confidence": 0.99
    },
    "area": {
      "value": "area/SkiaSharp",
      "confidence": 0.99
    },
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
      "errorMessage": "Internal disposal can zero the cached singleton wrapper handle and release the native singleton resource.",
      "reproQuality": "complete",
      "targetFrameworks": [
        "net11.0"
      ]
    },
    "reproEvidence": {
      "stepsToReproduce": [
        "Access SKFontManager.Default as a process-wide singleton.",
        "Invoke the internal disposal path used by ownership teardown or finalization.",
        "Access SKFontManager.Default again and observe that the cached wrapper handle has been invalidated on the unfixed code path."
      ],
      "environmentDetails": "Managed C# binding; the generated workflow report states the focused singleton regression test failed before the fix and passed after it. The isolated singleton project passed 2/2 after the fix, and the broader singleton tests passed 13/13.",
      "relatedIssues": [
        5984
      ],
      "repoLinks": [
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/5984",
          "description": "Draft managed fix proposing an immortal-singleton registration path; it references and fixes #5983 but is not merged."
        }
      ]
    },
    "fixStatus": {
      "likelyFixed": false,
      "confidence": 0.98,
      "reason": "The proposed fix is in open draft PR #5984 and has not shipped to the repository branch, so the issue remains actionable despite the fix being demonstrated in the PR workflow.",
      "relatedPRs": [
        5984
      ]
    }
  },
  "analysis": {
    "summary": "Singleton accessors such as SKFontManager.Default use a dispose-protected wrapper that only makes public Dispose() a no-op. SKNativeObject.DisposeInternal() deliberately ignores IgnorePublicDispose, calls the cleanup body, and zeroes Handle; finalization follows the same internal teardown behavior. HandleDictionary then deregisters or replaces the wrapper, while the accessor's static cache can continue returning the invalid object. The root fix is to make process-wide singleton registration immune to public disposal, internal ownership teardown, and finalization.",
    "rationale": "The issue contains a concrete lifecycle failure and a focused regression test result, so it is a real type/bug rather than a question or enhancement. The affected implementation is in the core managed binding, and the leak is a process-wide native-resource ownership problem with reliability impact. No reporter version or platform regression is claimed. The open draft PR demonstrates a clear fix path but does not justify close-as-fixed until merged and shipped.",
    "keySignals": [
      {
        "text": "Process-wide singleton wrappers were routed through GetDisposeProtectedObject, which only suppresses public Dispose().",
        "source": "issue body",
        "interpretation": "The protection boundary is narrower than the lifecycle paths that can tear down native resources."
      },
      {
        "text": "SKFontManager.Default is created through GetDisposeProtectedObject.",
        "source": "binding/SkiaSharp/SKFontManager.cs:34-37",
        "interpretation": "The reported singleton path uses the shared dispose-protection mechanism."
      },
      {
        "text": "DisposeInternal() ignores IgnorePublicDispose, calls Dispose(true), and the cleanup body sets Handle to IntPtr.Zero.",
        "source": "binding/SkiaSharp/SKObject.cs:431-442 and 345-365",
        "interpretation": "Internal teardown can invalidate a dispose-protected singleton."
      },
      {
        "text": "The focused internal-disposal regression test failed on the pre-fix tree and passed after the fix.",
        "source": "issue body and pull request #5984",
        "interpretation": "The defect is empirically reproducible and the proposed correction has direct test coverage."
      }
    ],
    "codeInvestigation": [
      {
        "file": "binding/SkiaSharp/SKFontManager.cs",
        "lines": "34-37",
        "finding": "SKFontManager.Default caches the process-wide wrapper and creates it through GetDisposeProtectedObject.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKObject.cs",
        "lines": "289-317",
        "finding": "IgnorePublicDispose is documented and implemented as a public-dispose guard only; the comments explicitly state that finalization and DisposeInternal still tear down the wrapper.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKObject.cs",
        "lines": "345-365",
        "finding": "The cleanup body releases the native object when owned and then sets Handle to IntPtr.Zero.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/SKObject.cs",
        "lines": "431-442",
        "finding": "DisposeInternal claims disposal without checking IgnorePublicDispose and invokes the cleanup body.",
        "relevance": "direct"
      },
      {
        "file": "binding/SkiaSharp/HandleDictionary.cs",
        "lines": "72-80 and 191-193",
        "finding": "Dispose-protected wrappers are registered in the handle dictionary, while replacement disposal uses DisposeInternal, connecting ownership replacement to the invalidation path.",
        "relevance": "related"
      },
      {
        "file": "tests/Tests/SkiaSharp/SKSingletonInitTest.cs",
        "lines": "15-141",
        "finding": "Singleton tests verify identity, public-disposal protection, and that singleton handles remain valid; the test suite covers the affected shared registration behavior.",
        "relevance": "related"
      }
    ],
    "workarounds": [
      "There is no practical user-level workaround because the failing path is internal ownership teardown or finalization; use a build containing the merged singleton-lifetime fix when available."
    ],
    "nextQuestions": [
      "Confirm that the final merged fix covers every singleton accessor using the shared registration path, not only SKFontManager.Default.",
      "Verify the full unfiltered test suite after the fix in an environment with the required system fonts and Vulkan capabilities."
    ],
    "resolution": {
      "hypothesis": "The singleton cache keeps a managed wrapper alive, but internal disposal and finalization ignore the public-disposal protection flag, release the native singleton, and leave the cache pointing at an invalid wrapper.",
      "proposals": [
        {
          "title": "Make process-wide singleton wrappers immune to all teardown paths",
          "description": "Adopt the dedicated immortal-singleton registration approach proposed in draft PR #5984 so singleton wrappers cannot be destroyed by public disposal, internal ownership teardown, or finalization. Preserve existing public signatures and add regression coverage for internal disposal.",
          "category": "fix",
          "validated": "yes",
          "confidence": 0.98,
          "effort": "cost/s"
        }
      ],
      "recommendedProposal": "Make process-wide singleton wrappers immune to all teardown paths",
      "recommendedReason": "The draft PR identifies the shared lifecycle boundary, demonstrates a focused red-to-green regression test, preserves ABI, and covers the broader singleton registration path."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "ready-to-fix",
      "confidence": 0.98,
      "reason": "The root cause is identified in the shared managed disposal path and an open draft PR contains a tested fix, but the issue is not fixed in a merged release.",
      "suggestedReproPlatform": "linux"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply bug, core SkiaSharp, reliability, performance, memory-leak, and triaged labels.",
        "risk": "low",
        "confidence": 0.99,
        "labels": [
          "type/bug",
          "area/SkiaSharp",
          "tenet/performance",
          "tenet/reliability",
          "perf/memory-leak",
          "triage/triaged"
        ]
      },
      {
        "type": "link-related",
        "description": "Link the open draft fix PR for maintainer follow-through.",
        "risk": "low",
        "confidence": 0.99,
        "linkedIssue": 5984
      }
    ]
  }
}
```

</details>
