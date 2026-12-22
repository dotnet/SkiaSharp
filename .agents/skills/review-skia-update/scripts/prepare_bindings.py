"""Verify proposed generated trees with a trusted generator and no PR code execution."""
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

from check_deps import parse_deps
from check_generated_files import PROJECTS, run_check
from common import SHA, git


def unpack(root, sha, dest, *paths):
    """Materialize declared input trees, refusing links and special files."""
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile() as archive:
        subprocess.run(["git", "-C", str(root), "archive", sha, "--", *paths],
                       stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as entries:
            for entry in entries:
                if not (entry.isfile() or entry.isdir()):
                    raise ValueError(f"Unsupported archived entry: {entry.name}")
                entries.extract(entry, path=dest, filter="data")


def input_dirs(repo, sha, root):
    """Source directories the trusted configs read below one native root."""
    dirs = set()
    for config, source_root, *_ in PROJECTS:
        if source_root != root:
            continue
        text = git(["show", f"{sha}:binding/{config}"], repo)
        data = json.loads(re.sub(r"(?m)^\s*//.*$", "", text))
        dirs.update(data.get("headers", {}))
        dirs.update(data.get("source", {}))
    if not dirs or any(d.startswith(("/", ".")) or ".." in d.split("/") for d in dirs):
        raise ValueError(f"Unexpected generator input directories for {root}: {sorted(dirs)}")
    return sorted(dirs)


def check_pinned_bindings(repo, skia, companion_base, companion_head, skia_head, output):
    configs = [f"binding/{config}" for config, *_ in PROJECTS]
    tooling = ["utils/SkiaSharpGenerator", "global.json", "nuget.config", *configs]
    if git(["diff", "--name-only", companion_base, companion_head, "--", *tooling], repo):
        raise ValueError("Generator or configuration differs from the trusted companion base")

    deps = parse_deps(git(["show", f"{skia_head}:DEPS"], skia))
    harfbuzz = deps["harfbuzz"]
    url, revision = harfbuzz["url"], harfbuzz["revision"]
    if url.rstrip("/") not in {
        "https://github.com/harfbuzz/harfbuzz", "https://github.com/harfbuzz/harfbuzz.git",
        "https://chromium.googlesource.com/external/github.com/harfbuzz/harfbuzz",
        "https://chromium.googlesource.com/external/github.com/harfbuzz/harfbuzz.git",
        "https://skia.googlesource.com/third_party/harfbuzz",
    } or not SHA.fullmatch(revision):
        raise ValueError("Unrecognized HarfBuzz input in Skia DEPS")

    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        inputs, binary, trusted = (work / name for name in ("inputs", "generator", "trusted"))
        expected = [f"binding/{project}/Generated" for _, _, project in PROJECTS]
        unpack(repo, companion_head, inputs, *expected)
        native = inputs / "externals/skia"
        # Only the trusted configs' inputs: unrelated Skia trees may hold symlinks.
        unpack(skia, skia_head, native, *input_dirs(repo, companion_base, "externals/skia"))
        hb = work / "harfbuzz"
        hb.mkdir()
        git(["init", "--quiet"], hb)
        git(["fetch", "--depth=1", "--no-tags", url, revision], hb)
        if git(["rev-parse", "FETCH_HEAD"], hb).strip() != revision:
            raise ValueError("HarfBuzz checkout does not match the recorded revision")
        hb_root = "externals/skia/third_party/externals/harfbuzz"
        unpack(hb, revision, inputs / hb_root, *input_dirs(repo, companion_base, hb_root))
        unpack(repo, companion_base, trusted, *tooling)
        subprocess.run(
            ["dotnet", "build", "utils/SkiaSharpGenerator/SkiaSharpGenerator.csproj",
             "--output", str(binary)], cwd=trusted, check=True,
        )

        def generate(config, root, dest, log):
            subprocess.run(
                ["dotnet", str(binary / "SkiaSharpGenerator.dll"), "generate",
                 "--root", str(root), "--config", str(trusted / "binding" / config),
                 "--output", str(dest)],
                cwd=work, stdout=log, stderr=subprocess.STDOUT, check=True,
            )

        return run_check(inputs, output, generate=generate)
