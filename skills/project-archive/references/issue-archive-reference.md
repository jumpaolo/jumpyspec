# Issue archival reference

## Sources and outcomes

The single registry stays at `<project-docs>/_issues/00_issues.md`. Move the detail from `_issues/ISS-NNNN.md` to `_archive/issues/ISS-NNNN.md` within the same project, including nested layouts. This is part of `project-archive`; do not create another skill or registry for archived issues.

| Active registry/detail state | Treatment |
| --- | --- |
| `[x]` Resolved | Archivable with documented final verification. |
| `[-]` Rejected / duplicate | Archivable with a reason; preserve the canonical reference for duplicates. |
| `[ ]`, `[!]`, `[~]`, `[>]` | Open; absorbed work still needs a terminal outcome. |
| Missing/conflicting states | Apply the common verification/clarification workflow; do not invent closure. |

After archival, the index uses `[a]` while the detail keeps `[x]`/`[-]`. Closure and relocation are distinct. A linked story/TD completion or a commit does not prove issue resolution. A duplicate may be archived while its canonical issue is open; preserve the reference without closing the canonical issue.

## Targeted index changes

Keep the register row; update only its state cell and ID link destination. Preserve title, area, severity, origin, related work, outcome, escaped pipes, and backticks.

~~~markdown
| `[a]` | [ISS-0001](../_archive/issues/ISS-0001.md) | Title | Area | Medium | Origin | APP-001 | Verification complete |
~~~

Do not delete/recreate the row with defaults. Add `[a]` only when absent from the existing status legend table, preserving subsequent notes/tables:

~~~markdown
| `[a]` | Archived | Detail in `../_archive/issues/`; terminal outcome retained in detail. |
~~~

A detail without an index row may move only with certain closure, but report the missing index update rather than scaffolding it. A registry-only terminal row remains `[x]`/`[-]`; do not mark a file archived without a move.

## Links after relocation

Before moving, resolve each relative detail link from its original directory and record the logical destination. Recompute only its relative path from the final location. Do not replace every ID or prefix mechanically: prose, logs, identifiers, and example commands are not links. Preserve labels, queries, and fragments.

| Reference from moved detail | Typical final path |
| --- | --- |
| Index | `../../_issues/00_issues.md` |
| Active issue | `../../_issues/ISS-NNNN.md` |
| Another archived issue or same-batch issue | `ISS-NNNN.md` |
| Active TD | `../../_tech_debt/TD-NNNN.md` |
| Archived TD | `../tech_debt/TD-NNNN.md` |
| Attachment retained under active issue assets | `../../_issues/assets/<name>` |

Verify every actual destination, including archived stories and attachments; these examples assume existing paths. Do not move shared attachments just to preserve an old relative path.

Search project documents for incoming links resolving to the old detail path, especially duplicate/canonical references. Fix only affected destinations, not the caller's content or state. This targeted repair can include an already archived issue without authorizing changes to its evidence, verification, dates, or metadata. Explicit repository immutability rules take precedence: report historical links that cannot be repaired.

For a batch, map all source/final destinations first. Check inline links, images, reference-style links, and fragments. Preserve ambiguous formats and report pending checks rather than claiming complete link maintenance.

## Collisions and repetition

- Check index, terminal state, and destination first. Never overwrite or merge a destination file/symlink.
- If only the archive detail exists, do not move it again. Complete only missing row/legend/link updates with verifiable closure; if already consistent, write nothing.
- If both locations exist, report the collision without deleting content or changing state. If neither exists, do not create substitutes.
- Never mark a still-active detail `[a]`. A successful move with a failed index update remains partially complete until reconciled.

IDs remain reserved forever, including incomplete registries. The issue tracker's own scaffold checks registry, active files, and archived details when allocating the next ID, without writing to archives. Archiving only issues does not synchronize planning/execution priorities or change linked tasks, TDs, or stories.
