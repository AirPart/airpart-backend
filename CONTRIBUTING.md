# Contributing

## Before you write code

### Architecture Decision Records (ADRs)

Before writing code for non-trivial changes (e.g., choosing a library, modifying database schemas, integrating third-party services, or altering system patterns), do **not** immediately create a new ADR. Always assess existing architectural decisions first to maintain consistency across the codebase.

#### Decision Flow

1. **Review existing ADRs:** Check `knowledge-base/README.md#adr-index` to see if an ADR already addresses your topic or domain.
2. **Path A — Aligned with an existing ADR:**
   - If your change refines, expands, or updates an existing decision, do **not** create a new file.
   - Propose the update directly to the existing ADR file (`knowledge-base/adr/NNNN-topic.md`) under a new revision section (e.g., `## Amendments / Updates [Date/Issue]`).
   - Commit the ADR update first or alongside your PR.
3. **Path B — Introduces a fundamentally new decision:**
   - If no existing ADR covers the approach or if a previous decision is being superseded:
     1. Copy `knowledge-base/adr/_TEMPLATE.md` to `knowledge-base/adr/NNNN-kebab-case-title.md` (use the next sequential free number).
     2. If superseding an older ADR, update the older ADR's status to `Superseded by NNNN`.
     3. Commit the new ADR record in a dedicated commit **before** beginning feature implementation.
     4. Append the new ADR entry to the index table in `knowledge-base/README.md#adr-index`.

> Detailed naming conventions, lifecycle statuses (Proposed, Accepted, Superseded), and review policies are documented in `knowledge-base/README.md`.

## Code style

### Design Patterns & Software Architecture

We follow strict Clean Code principles to ensure maximum readability, maintainbility, and modularity across the codebase:

- **File length:** Sourece code files must not exceed **400 lines**. As a rule of thumb, strive to keep files between **100 and 200 lines**, depending on the class, module, or responsibility boundaries. Smaller files are easier to reason about, test, and refactor.
- **Line Width:** The maximum width of any line of code or documentation must not exceed **120 characters**. Configure your editor or formatter (e.g., Prettier, Black, EditorConfig) accordingly to wrap or break lines cleanly.

All codebase additions and refactors must strictly respect established software engineering patterns to ensure maintainability, testability, and separation of concerns.

- **New Features (Architectural Implementation):**
  - When introducing a new capability, you must adopt an appropriate, standard design pattern (e.g., _Service Layer_, _Strategy_, _Factory_, _Observer_, or _Repository pattern_ where applicable in Django).
  - Explicitly justify your architectural choice in the PR description: Explain which pattern was implemented, the problem it solves, and why it is well-suited for this domain entity.
- **Modifications / Enhancements (Pattern Evolution):**
  - When modifying an existing feature, do not bypass or break the underlying design pattern.
  - You must document in your PR description how your modification fits into and extends the existing pattern (e.g., adding a new concrete implementation in a Strategy setup, or registering a new sub-service without violating the Open/Closed Principle - OCP).

## Branches

`<issue-number><type>/<kebab-case-topic>`, for example `85-docs/knowledge-base-structure` or
`85-feat/invoice-approval`.

## Commit messages

Conventional Commits, with the issue referenced in the footer:

```bash
<type>(<scope>): <imperative summary>

<body: why, not what>

Refs: #NN
`Closes: #NN` only when the change genuinely completes the issue.
```

### Atomic Commits & File Grouping

Commits must be **atomic**, meaning each commit must represent a single, focused, and cohesive logical change. Avoid monolithic or cluttered commits that group unrelated files together.

- **Single Responsibility per Commit:** Only stage and commit files that are directly related to the same operational context.
- **Separation of Concerns:**
  - If a task touches multiple components (e.g., modifying a database model, updating a presentation/UI view, and altering project configurations), split them into separate commits.
  - Do **not** commit disparate files in a single sweep (avoid blind `git add .`).
- **Multi-file Commits:** Grouping multiple files in one commit is **only** permitted if they are strictly interdependent and part of the same logical unit (e.g., a Django model change along with its generated migration and corresponding unit test). Otherwise, separate them into dedicated commits with distinct commit messages.

## Pull Requests (PRs)

Every Pull Request is evaluated automatically by the **`pr-score` gatekeeper**
(see the scoring table below). A PR is only merged when it meets the minimum
score (`80/100` by default) **and** has no failing CI, **and** is mergeable.
A PR that does not pass is automatically **closed** — so the rules below are
mandatory, not optional.

To keep code reviews effective, maintain high code quality, and prevent merge
conflicts, we strictly practice **Micro-PRs**.

- **Diff Size Constraint (line budget, not file count):**
  - **Full score (20/20):** total changed lines (`additions + deletions`) **≤ 200**.
  - **Acceptable (15/20):** ≤ 500 lines — only when the change is genuinely indivisible.
  - **At risk (5/20):** ≤ 1000 lines — requires reviewer justification.
  - **Rejected (0/20):** **> 1000** changed lines — the PR is blocked and must be split.
  - Note: the gatekeeper counts **lines added + lines removed**, not the number
    of files. A PR touching 2 files with 900 changed lines scores worse than a
    PR touching 4 files with 150 changed lines. Keep diffs small and focused;
    avoid drive-by reformatting, whitespace churn, or regenerated files unless
    required.
- **File Limit Constraint (review hygiene):** A single Pull Request should
  **not modify more than 3 files** (excluding auto-generated lock files if
  explicitly required). This keeps reviews readable even though the gatekeeper
  scores line count.
- **Decomposing Large Tasks:**
  - If a feature or task spans across more than 3 files **or exceeds 200 changed
    lines**, you must break the task down into smaller, incremental, and
    logically independent chunks.
  - Each smaller PR must deliver a functional, tested slice of work that does
    not break the application (e.g., PR 1: Model & Migration, PR 2:
    Service/Repository Layer, PR 3: Views/Serializers).
  - Open a PR for each verified chunk, get it reviewed and merged, and only then
    proceed to the subsequent chunk.
- **CI Must Be Green (30/30):**
  - All required CI workflows must exist for the PR and finish with
    `SUCCESS`, `NEUTRAL`, or `SKIPPED`.
  - A failing, cancelled, or action-required check scores **0** on CI and
    automatically **blocks the PR** regardless of total score.
  - Do not request review while CI is still running (`IN_PROGRESS` / `QUEUED` /
    `PENDING`). Wait until every check has concluded green.
  - If the repository has no CI configured at all, CI scores only 15/30 — so
    make sure the relevant test/lint workflow runs on your branch.
- **Peer Reviews (25/25):**
  - **Approved** = full 25 points. **Changes requested** = **0 points** and the
    PR will not merge — address the feedback and get the review re-approved.
  - Awaiting review or no reviews = 10 points. To reach the 80-point threshold
    safely, every PR needs **at least one approval** from a peer reviewer.
- **Conversations Resolved (15/15):**
  - Every inline review comment / review thread must be marked **Resolved**
    before merge. Even **one** unresolved thread scores **0/15**.
  - If a comment is obsolete, reply and resolve it explicitly — do not leave
    threads open.
- **Hygiene & Mergeability (10/10):**
  - Open the PR as **Ready for review (not Draft)** — a Draft PR loses points.
  - Keep your branch up to date with the base branch so the PR is
    **`MERGEABLE`** with **no conflicts**. A conflicting PR is automatically
    blocked and cannot merge.
- **Review Readiness:** Every PR must adhere to the Definition of Done (DoD)
  before being requested for review.

### Gatekeeper Scoring Summary

| Metric                |   Max   | Full points when                                       |
| :-------------------- | :-----: | :----------------------------------------------------- |
| CI / Tests            |   30    | All checks concluded `SUCCESS`/`NEUTRAL`/`SKIPPED`     |
| Peer Reviews          |   25    | At least one `APPROVED` review, no `CHANGES_REQUESTED` |
| Conversations         |   15    | Zero unresolved review threads                         |
| Diff Size             |   20    | `additions + deletions <= 200`                         |
| Hygiene / Conflicts   |   10    | Not Draft + `MERGEABLE` (no conflicts)                 |
| **Total / Threshold** | **100** | **>= 80 to merge (default)**                           |

### Pre-Submit Checklist to Score 80+

Run this locally before requesting review (or run the gatekeeper itself with
`pr-score <pr> --min-score 80`):

- [ ] Diff is `<= 200` changed lines (or split into multiple Micro-PRs).
- [ ] All CI checks are configured and finished green.
- [ ] At least one peer has **Approved**; no open _Changes requested_.
- [ ] All review threads are **Resolved**.
- [ ] PR is **not Draft** and shows **no merge conflicts** (`MERGEABLE`).

## Definition of done

- [ ] Tests pass locally **and** all CI checks pass on the PR (green).
- [ ] Pull Request total diff is `<= 200` changed lines (`additions + deletions`),
      or the task was split into smaller Micro-PRs.
- [ ] Pull Request modifies at most 3 files (excluding lock files).
- [ ] No secrets, `.env` files, virtualenvs or database files are committed.
- [ ] A decision that was not obvious has an ADR.
- [ ] Code adheres to style limits (max 400 lines per file, 120 chars per line).
- [ ] The knowledge base index is updated.
- [ ] PR is opened as **Ready (not Draft)**, has **no merge conflicts**, and
      all review conversations are **Resolved**.
