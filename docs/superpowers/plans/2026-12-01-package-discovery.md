# Package discovery and publication plan

> **For agentic workers:** Use superpowers:executing-plans for sequential execution.

**Goal:** Help developers and AI coding agents find, assess and install event-forecast
through accurate README content, PyPI metadata and source-project links.

**Architecture:** Keep README as the shared GitHub/PyPI description. Add standard
package keywords/classifiers/URLs and short text documentation for agents. Publish
0.1.2 through the existing Trusted Publisher without changing forecasting code.

**Tech stack:** Python packaging, Markdown, TOML, GitHub Actions, PyPI.

**Spec:** The user requested updated README/PyPI metadata, a live NYC Tomorrow link,
the source repositories and origin story, and easier discovery by AI agents.

## Constraints and review focus

- Keep dependencies, forecasting behavior and archived numerical results unchanged.
- Preserve existing tags, distributions and Zenodo records; do not label 0.1.2
  with the version-specific 0.1.1 DOI.
- Describe the live application as the origin/reference use case, not an already
  migrated consumer of the standalone package.
- Verify executable examples and distinguish wheel contents from checkout fixtures.
- Use factual, task-relevant metadata, not unsupported accuracy or adoption claims.

## Tasks

- [x] Update README, pyproject metadata, citation/version fields, changelog and
  extraction/publishing documentation; add docs/agent-guide.md and llms.txt.
- [x] Include llms.txt in the sdist and check all three README Python examples
  through the existing scripts/check_wheel.py helper.
- [ ] Validate distributions and CFF; review public API claims, versioned links,
  metadata and source-only version change; commit and run the existing CI matrix.
- [ ] Update GitHub description/topics, tag v0.1.2, publish with publish.yml and
  create the GitHub release with the exact published distribution artifacts.
- [ ] Verify public PyPI description/metadata, distribution hashes, installation
  and examples in a clean environment; record publication evidence.
