# Aubrey's Seneca volume and CTS derivatives

This directory contains the complete TEI source for Aubrey Stewart's 1889
translation of Seneca's *Minor Dialogues, together with the Dialogue On
Clemency*. The volume preserves the title matter, translator's preface, table
of contents, printed page boundaries, all eleven translated works, notes, and
index. The publisher's catalogue bound after the index is not part of the
intellectual volume and is not included.

The CTS texts under `data/` are derived publications, not replacements for the
volume source. Each contains one work and mirrors the book, chapter, and
section citation hierarchy of its canonical Latin counterpart. Ten works use
the `stoa0255` textgroup; *De clementia* follows the canonical Latin identifier
`phi1017.phi014`.

The `review/` directory preserves the page-model decisions, the section
alignment decisions, and the manual correction for printed page 208 that were
applied before publication.

Validation on 2026-12-24:

- all installed XML is well-formed;
- every English book/chapter/section key exactly matches a Latin key;
- `hooktest -f stoa0255` passes 10 of 10 texts at 100% coverage;
- `hooktest -f phi1017` passes 1 of 1 texts at 100% coverage.

