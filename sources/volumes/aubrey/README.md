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

## *On Benefits*

`aubrey.seneca-on-benefits.1912.xml` contains the complete supplied Bell
volume: half-title and title matter, Aubrey Stewart's preface, contents, all
seven books of *De Beneficiis*, printed page boundaries, and notes. Stewart's
translation was first published in 1887; the transcribed witness is the 1912
reprint. The preface records that Stewart followed Gertz's Berlin 1876 Latin
edition for the translation.

The CTS derivative is installed as
`data/phi1017/phi013/phi1017.phi013.aubrey1887-eng1.xml`. It mirrors the
canonical Latin hierarchy of 7 books, 228 chapters, and 906 sections. Seven
human-adjudicated section boundaries retain `cert="low"` and
`ana="#needs-latin-boundary-review"` until the Latin divisions are rechecked.
The corresponding decisions and comparison manifest are preserved under
`review/benefits/`.

Validation on 2026-12-25:

- the whole-volume source passes the repository EpiDoc Relax NG schema;
- the CTS text and metadata pass `hooktest -f phi1017.phi013` at 100% coverage;
- all English book/chapter/section keys exactly match the canonical Latin text.

