# Issue Triage Report — #6037

| Field | Value |
|-------|-------|
| Repository | dotnet/SkiaSharp |
| Analyzed | 2026-12-23T02:42:17Z |
| Type | type/enhancement (0.98 (98%)) |
| Area | area/Build (0.99 (99%)) |
| Suggested action | needs-investigation (0.94 (94%)) |

**Issue Summary:** Tracks the remaining CI, package, documentation, release, and cross-repository validation needed after moving SkiaSharp and its Skia fork from the mono organization to dotnet.

**Analysis:** The migration work is primarily a build and automation compatibility gap: repository ownership moved to dotnet, but CI resources, mirror rewrites, generated links, workflow guards, caches, and cross-repository write paths require coordinated updates and validation. The current checkout has canonical dotnet Skia references, while compatibility code still explicitly handles legacy mono identities, so completion requires branch-specific and post-transfer verification rather than a product-code fix.

**Recommendations:** **needs-investigation** — The checklist remains open and calls for exact branch, CI, package, documentation, and cross-repository validation after the transfer; the issue is actionable but not yet ready to close from source inspection alone.

---

## Classification

| Field | Value |
|-------|-------|
| Type | type/enhancement |
| Area | area/Build |
| Platforms | — |
| Backends | — |
| Tenets | tenet/compatibility, tenet/reliability |
| Perf | — |
| Partner | — |

## Evidence

### Reproduction

1. Review the transfer checklist and identify unchecked repository, CI, package, documentation, release, and project-board validation items.
2. Inspect current automation for old repository or mirror identities and verify each affected main and release branch.
3. Run the listed CI, package, documentation, and cross-repository smoke validations after the migration changes land.

**Environment:** Repository transfer across dotnet/SkiaSharp, dotnet/skia, Azure DevOps internal/public pipelines, GitHub Actions, Pages, packages, and the SkiaSharp backlog project.

**Related issues:** #4959, #6039, #6040, #6041

**Repository links:**
- https://github.com/dotnet/SkiaSharp/pull/6019 — Main-branch repository, CI, package metadata, and tooling migration PR; closed before this checklist was fully validated.
- https://github.com/dotnet/SkiaSharp/pull/6021 — Release 4.158.x CI and package metadata backport.
- https://github.com/dotnet/SkiaSharp/pull/6022 — Release 4.156.x CI and package metadata backport.
- https://github.com/dotnet/SkiaSharp/pull/6023 — Release 4.159.x CI and package metadata backport.
- https://github.com/dotnet/SkiaSharp/pull/6027 — Related Alpine CI bootstrap fix referenced in the tracker.

## Analysis

### Technical Summary

The migration work is primarily a build and automation compatibility gap: repository ownership moved to dotnet, but CI resources, mirror rewrites, generated links, workflow guards, caches, and cross-repository write paths require coordinated updates and validation. The current checkout has canonical dotnet Skia references, while compatibility code still explicitly handles legacy mono identities, so completion requires branch-specific and post-transfer verification rather than a product-code fix.

### Rationale

The issue is a scoped infrastructure enhancement and migration checklist, not a user-facing runtime bug or documentation-only request. Its parent tracker establishes compatibility and reliability goals, and the linked implementation PRs document concrete failures from retired internal resources and stale repository URLs. Current source inspection confirms both the canonical dotnet paths and deliberate legacy compatibility handling.

### Key Signals

- "The SkiaSharp and Skia repositories have moved to dotnet. This is the single checklist for the remaining transfer work across main and the active release branches." — **issue body** (This is an open migration tracking item with explicit branch and validation scope.)
- "The internal package and test runs were canceled because the YAML referenced the deleted internal/mono-skia resource." — **#6019 description** (The migration has caused concrete CI failures requiring coordinated infrastructure changes.)
- "Older target branches may still register the pre-transfer URL." — **.github/workflows/auto-skia-submodule-sync.yml** (The implementation intentionally supports legacy manifests while normalizing them to dotnet/skia.)

### Code Investigation

| File | Lines | Relevance | Finding |
|------|-------|-----------|---------|
| `.gitmodules` | 1-3 | direct | The externals/skia submodule is configured with the canonical https://github.com/dotnet/skia.git URL and skiasharp branch. |
| `.github/workflows/auto-skia-submodule-sync.yml` | 65-84 | direct | The sync workflow reads the submodule URL dynamically, validates the dotnet/skia branch SHA, and accepts the legacy mono/skia manifest URL before rewriting it to dotnet/skia. |
| `.github/scripts/skia-sync-detect.sh` | 246-305 | direct | Sync detection resolves release branches against dotnet/skia and compares upstream work through the dotnet/skia repository, making repository identity part of release automation correctness. |
| `scripts/azure-templates-jobs-bootstrapper.yml` | 94-95 | direct | The internal build bootstrapper rewrites the public dotnet/skia URL to the internal Azure mirror, showing the package build path depends on the post-transfer mirror identity. |
| `.github/workflows/track-artifact-sizes.yml` | 66-75 | related | Artifact-size tracking still recognizes the historical mono-SkiaSharp check name as an active external identity, matching the issue's requirement to preserve compatibility names while changing repository ownership. |

### Workarounds

- There is no end-user product workaround; the practical mitigation is to keep legacy repository and cache identities accepted until all main and release-branch CI, package, documentation, and write-path validations pass.

### Next Questions

- Which checklist items remain incomplete after the closed migration PRs and release backports are verified on their landed branch tips?
- Have Azure pipeline 345, internal package/test pipelines, Pages, project-board writes, and cross-repository syncs all succeeded after the transfer?
- Can the remaining legacy compatibility allowlists be removed without breaking historical manifests, cache keys, or required check names?

### Resolution Proposals

**Hypothesis:** Residual repository-owner and mirror identities, plus unverified external integrations, are the remaining source of migration risk; the issue should stay open until branch-specific CI and post-transfer validation evidence is attached.

1. **Complete branch-specific transfer validation** — investigation, confidence 0.95 (95%), cost/m
   - Verify the landed main and release-branch changes with exact package/test runs, Azure resource resolution, submodule sync, Pages, package metadata, and cross-repository write-path checks, then update this tracker with evidence.
2. **Retain compatibility until validation closes** — workaround, confidence 0.90 (90%), cost/s
   - Keep explicit handling for pre-transfer manifests, historical cache/check names, and redirected legacy URLs until all destination paths are proven, then remove only obsolete compatibility code through a separate reviewed change.

**Recommended proposal:** Complete branch-specific transfer validation

**Why:** The tracker records migration work that has concrete CI failure evidence and multiple branch-specific changes; closure should follow successful validation, not merely the existence of merged implementation PRs.

## Recommendations

### Actionability

| Field | Value |
|-------|-------|
| Suggested action | needs-investigation |
| Confidence | 0.94 (94%) |
| Reason | The checklist remains open and calls for exact branch, CI, package, documentation, and cross-repository validation after the transfer; the issue is actionable but not yet ready to close from source inspection alone. |
| Suggested repro platform | linux |

### Automatable Actions

| Type | Risk | Confidence | Description | Details |
|------|------|------------|-------------|---------|
| update-labels | low | 0.98 (98%) | Apply the enhancement, build, compatibility, reliability, and triaged labels. | labels=type/enhancement, area/Build, tenet/compatibility, tenet/reliability, triage/triaged |
| add-comment | low | 0.90 (90%) | Record that the issue is an infrastructure migration checklist requiring landed-branch and post-transfer validation before closure. | — |

**Comment draft for `add-comment`:**

```markdown
Triage: this is a build/automation migration checklist, not a runtime defect. Current source uses canonical dotnet/skia references while retaining explicit legacy mono compatibility for older manifests and external check names. Keep the tracker open until the main and release-branch package, CI, documentation, Pages, project-board, and cross-repository write validations are confirmed.
```

<details>
<summary>Raw JSON</summary>

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "number": 6037,
    "repo": "dotnet/SkiaSharp",
    "analyzedAt": "2026-12-23T02:42:17Z",
    "currentLabels": []
  },
  "summary": "Tracks the remaining CI, package, documentation, release, and cross-repository validation needed after moving SkiaSharp and its Skia fork from the mono organization to dotnet.",
  "classification": {
    "type": {
      "value": "type/enhancement",
      "confidence": 0.98
    },
    "area": {
      "value": "area/Build",
      "confidence": 0.99
    },
    "tenets": [
      "tenet/compatibility",
      "tenet/reliability"
    ]
  },
  "evidence": {
    "reproEvidence": {
      "stepsToReproduce": [
        "Review the transfer checklist and identify unchecked repository, CI, package, documentation, release, and project-board validation items.",
        "Inspect current automation for old repository or mirror identities and verify each affected main and release branch.",
        "Run the listed CI, package, documentation, and cross-repository smoke validations after the migration changes land."
      ],
      "environmentDetails": "Repository transfer across dotnet/SkiaSharp, dotnet/skia, Azure DevOps internal/public pipelines, GitHub Actions, Pages, packages, and the SkiaSharp backlog project.",
      "relatedIssues": [
        4959,
        6039,
        6040,
        6041
      ],
      "repoLinks": [
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/6019",
          "description": "Main-branch repository, CI, package metadata, and tooling migration PR; closed before this checklist was fully validated."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/6021",
          "description": "Release 4.158.x CI and package metadata backport."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/6022",
          "description": "Release 4.156.x CI and package metadata backport."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/6023",
          "description": "Release 4.159.x CI and package metadata backport."
        },
        {
          "url": "https://github.com/dotnet/SkiaSharp/pull/6027",
          "description": "Related Alpine CI bootstrap fix referenced in the tracker."
        }
      ]
    }
  },
  "analysis": {
    "summary": "The migration work is primarily a build and automation compatibility gap: repository ownership moved to dotnet, but CI resources, mirror rewrites, generated links, workflow guards, caches, and cross-repository write paths require coordinated updates and validation. The current checkout has canonical dotnet Skia references, while compatibility code still explicitly handles legacy mono identities, so completion requires branch-specific and post-transfer verification rather than a product-code fix.",
    "rationale": "The issue is a scoped infrastructure enhancement and migration checklist, not a user-facing runtime bug or documentation-only request. Its parent tracker establishes compatibility and reliability goals, and the linked implementation PRs document concrete failures from retired internal resources and stale repository URLs. Current source inspection confirms both the canonical dotnet paths and deliberate legacy compatibility handling.",
    "keySignals": [
      {
        "text": "The SkiaSharp and Skia repositories have moved to dotnet. This is the single checklist for the remaining transfer work across main and the active release branches.",
        "source": "issue body",
        "interpretation": "This is an open migration tracking item with explicit branch and validation scope."
      },
      {
        "text": "The internal package and test runs were canceled because the YAML referenced the deleted internal/mono-skia resource.",
        "source": "#6019 description",
        "interpretation": "The migration has caused concrete CI failures requiring coordinated infrastructure changes."
      },
      {
        "text": "Older target branches may still register the pre-transfer URL.",
        "source": ".github/workflows/auto-skia-submodule-sync.yml",
        "interpretation": "The implementation intentionally supports legacy manifests while normalizing them to dotnet/skia."
      }
    ],
    "codeInvestigation": [
      {
        "file": ".gitmodules",
        "lines": "1-3",
        "finding": "The externals/skia submodule is configured with the canonical https://github.com/dotnet/skia.git URL and skiasharp branch.",
        "relevance": "direct"
      },
      {
        "file": ".github/workflows/auto-skia-submodule-sync.yml",
        "lines": "65-84",
        "finding": "The sync workflow reads the submodule URL dynamically, validates the dotnet/skia branch SHA, and accepts the legacy mono/skia manifest URL before rewriting it to dotnet/skia.",
        "relevance": "direct"
      },
      {
        "file": ".github/scripts/skia-sync-detect.sh",
        "lines": "246-305",
        "finding": "Sync detection resolves release branches against dotnet/skia and compares upstream work through the dotnet/skia repository, making repository identity part of release automation correctness.",
        "relevance": "direct"
      },
      {
        "file": "scripts/azure-templates-jobs-bootstrapper.yml",
        "lines": "94-95",
        "finding": "The internal build bootstrapper rewrites the public dotnet/skia URL to the internal Azure mirror, showing the package build path depends on the post-transfer mirror identity.",
        "relevance": "direct"
      },
      {
        "file": ".github/workflows/track-artifact-sizes.yml",
        "lines": "66-75",
        "finding": "Artifact-size tracking still recognizes the historical mono-SkiaSharp check name as an active external identity, matching the issue's requirement to preserve compatibility names while changing repository ownership.",
        "relevance": "related"
      }
    ],
    "workarounds": [
      "There is no end-user product workaround; the practical mitigation is to keep legacy repository and cache identities accepted until all main and release-branch CI, package, documentation, and write-path validations pass."
    ],
    "nextQuestions": [
      "Which checklist items remain incomplete after the closed migration PRs and release backports are verified on their landed branch tips?",
      "Have Azure pipeline 345, internal package/test pipelines, Pages, project-board writes, and cross-repository syncs all succeeded after the transfer?",
      "Can the remaining legacy compatibility allowlists be removed without breaking historical manifests, cache keys, or required check names?"
    ],
    "resolution": {
      "hypothesis": "Residual repository-owner and mirror identities, plus unverified external integrations, are the remaining source of migration risk; the issue should stay open until branch-specific CI and post-transfer validation evidence is attached.",
      "proposals": [
        {
          "title": "Complete branch-specific transfer validation",
          "description": "Verify the landed main and release-branch changes with exact package/test runs, Azure resource resolution, submodule sync, Pages, package metadata, and cross-repository write-path checks, then update this tracker with evidence.",
          "category": "investigation",
          "confidence": 0.95,
          "effort": "cost/m"
        },
        {
          "title": "Retain compatibility until validation closes",
          "description": "Keep explicit handling for pre-transfer manifests, historical cache/check names, and redirected legacy URLs until all destination paths are proven, then remove only obsolete compatibility code through a separate reviewed change.",
          "category": "workaround",
          "confidence": 0.9,
          "effort": "cost/s"
        }
      ],
      "recommendedProposal": "Complete branch-specific transfer validation",
      "recommendedReason": "The tracker records migration work that has concrete CI failure evidence and multiple branch-specific changes; closure should follow successful validation, not merely the existence of merged implementation PRs."
    }
  },
  "output": {
    "actionability": {
      "suggestedAction": "needs-investigation",
      "confidence": 0.94,
      "reason": "The checklist remains open and calls for exact branch, CI, package, documentation, and cross-repository validation after the transfer; the issue is actionable but not yet ready to close from source inspection alone.",
      "suggestedReproPlatform": "linux"
    },
    "actions": [
      {
        "type": "update-labels",
        "description": "Apply the enhancement, build, compatibility, reliability, and triaged labels.",
        "risk": "low",
        "confidence": 0.98,
        "labels": [
          "type/enhancement",
          "area/Build",
          "tenet/compatibility",
          "tenet/reliability",
          "triage/triaged"
        ]
      },
      {
        "type": "add-comment",
        "description": "Record that the issue is an infrastructure migration checklist requiring landed-branch and post-transfer validation before closure.",
        "risk": "low",
        "confidence": 0.9,
        "comment": "Triage: this is a build/automation migration checklist, not a runtime defect. Current source uses canonical dotnet/skia references while retaining explicit legacy mono compatibility for older manifests and external check names. Keep the tracker open until the main and release-branch package, CI, documentation, Pages, project-board, and cross-repository write validations are confirmed."
      }
    ]
  }
}
```

</details>
