---
name: pr-description-writer
description: Use during the PR phase to assemble the final PR description from the pipeline's own docs (requirements, verification report, git diff) rather than writing it from scratch, so it stays consistent with everything already produced.
---

# PR description assembly

Do not write this from memory of the conversation — pull each section
from an actual artifact so it can't drift from what was really done.

| PR Section | Source |
|------------|--------|
| Summary | `docs/requirements.md` story summary, reworded to past tense ("what was built") |
| Changes Made | `git diff --stat` / `git log` since the branch point — real file list, not a guess |
| Test Evidence | `docs/verification-report.md` test run output |
| Known Limitations | every `Not Found` / `Open Question` collected from requirements.md, design-review.md, verification-report.md |
| Reviewer Checklist | the `code-review-checklist` skill's category list, as unchecked boxes |

## Format

```markdown
## Summary
...

## Changes Made
- `path/to/file` — reason

## Test Evidence
```
<paste test output>
```

## Known Limitations
- ...

## Reviewer Checklist
- [ ] Correctness
- [ ] Security
- [ ] Error Handling
- [ ] Test Coverage
- [ ] Code Clarity
- [ ] DRY Principle
- [ ] Dependency Safety
```
