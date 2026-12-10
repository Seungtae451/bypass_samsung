# <Project> GUI — design

## Intent
<One paragraph: what goes in, what comes out, who uses it, on which machine (e.g. Linux + one RTX 4090, restricted network).>

## Source of truth
- Upstream: <repo url> (<paper>, <license>), pinned as an unmodified git submodule at <commit>.
- Operations / order / defaults come from `<upstream path/file.py>` (`<function>`). Presets: <name> = <config file>.
- Deliberate differences from upstream: <list, with why>.
- Considered and not chosen: <alternative> (<why>).

## Non-goals
- No network access at run time unless a feature says so. No multi-user, no auth.
- Never modify the user's source data in place.

## Decisions
- Run model: stdlib `http.server` on 127.0.0.1:<port>, `page.html`, Host check, JSON POST only.
- Packaging: wheels for <packages> vendored for cp312 / x86_64 (`wheels/`, SHA256SUMS, uv in `wheels/tools/`), so setup
  needs no package index. <Heavy optional deps> come from PyPI / PYPI_MIRROR and are optional.
- Data: <format, versions supported, how output is written (.partial then rename), what is recorded>.
- <Other decisions> (user's choice, YYYY-MM-DD).

## Verified here (build environment: no GPU, no real data, no company network)
- `bash scripts/setup.sh` end to end with vendored wheels only (`--offline`).
- `--selftest`: <what it covers>.
- Browser walk-through (Playwright) of <flows>, no console errors.

## Open risks
- Not yet run on <real data / the GPU machine / the company mirror>. First run will tell <what>.
- Depends on upstream internals: <functions>; recheck on submodule bump.
