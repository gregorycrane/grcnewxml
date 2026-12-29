#!/usr/bin/env python3
"""Install the reviewed Gummere Volume II translation as CTS TEI.

The reviewed alignment and corrected notes remain separate working files in
scratch/jupn.  The published translation places each note in its first
referenced section and retains every printed alert as a local TEI reference.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

from lxml import etree


TEI = "http://www.tei-c.org/ns/1.0"
CTS = "http://chs.harvard.edu/xmlns/cts"
XML = "http://www.w3.org/XML/1998/namespace"
NS = {"tei": TEI, "ti": CTS}
URN = "urn:cts:latinLit:phi1017.phi015.gummere1920-eng2"
VERSION = "phi1017.phi015.gummere1920-eng2.xml"
ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "data/phi1017/phi015"
VOLUME_DIR = ROOT / "sources/volumes/gummere"
DEFAULT_RUN = Path(
    "/Users/gcrane/scratch/jupn/loeb_facing_workflow/runs/"
    "seneca_letters02_complete_scan"
)


def q(name: str) -> str:
    return f"{{{TEI}}}{name}"


def child(parent, name: str, value: str | None = None, **attributes):
    element = etree.SubElement(parent, q(name), **attributes)
    if value is not None:
        element.text = value
    return element


def replace_header(tree, note_count: int, low_count: int, alert_count: int):
    root = tree.getroot()
    old = root.find(q("teiHeader"))
    if old is not None:
        root.remove(old)
    header = etree.Element(q("teiHeader"))
    root.insert(0, header)
    file_desc = child(header, "fileDesc")
    titles = child(file_desc, "titleStmt")
    child(titles, "title", "Ad Lucilium Epistulae Morales", type="uniform")
    child(titles, "title", "Moral Letters to Lucilius, Volume II: Gummere's English translation", type="main")
    child(titles, "author", "Lucius Annaeus Seneca")
    resp = child(titles, "respStmt")
    resp.set(f"{{{XML}}}id", "gummere")
    child(resp, "resp", "English translation")
    child(resp, "name", "Richard Mott Gummere")
    resp = child(titles, "respStmt")
    resp.set(f"{{{XML}}}id", "gcrane")
    child(resp, "resp", "Correction review and TEI section alignment")
    child(resp, "name", "Gregory Crane")

    edition = child(file_desc, "editionStmt")
    child(edition, "edition", "Corrected and sectioned English text, letters 66–92", n="gummere1920-eng2")
    publication = child(file_desc, "publicationStmt")
    child(publication, "publisher", "Open Greek and Latin")
    child(publication, "date", "2026-12-28", when="2026-12-28")
    availability = child(publication, "availability")
    child(availability, "p", "Gummere's 1920 translation is in the public domain in the United States.")
    child(publication, "idno", URN, type="CTS-URN")

    source = child(file_desc, "sourceDesc")
    bibl = child(source, "biblStruct")
    monogr = child(bibl, "monogr")
    child(monogr, "author", "Lucius Annaeus Seneca")
    child(monogr, "title", "Ad Lucilium Epistulae Morales, Volume II, Letters LXVI–XCII", level="m")
    translator = child(monogr, "respStmt")
    child(translator, "resp", "Translated by")
    child(translator, "name", "Richard Mott Gummere")
    imprint = child(monogr, "imprint")
    child(imprint, "pubPlace", "London; New York")
    child(imprint, "publisher", "William Heinemann; G. P. Putnam's Sons")
    child(imprint, "date", "1920", when="1920")
    child(source, "p", "The English text and explanatory footnotes were checked against a scan of the 1920 facing-page Loeb volume. This transcription covers letters 66–92; the volume's preliminary matter is not transcribed here.")

    encoding = child(header, "encodingDesc")
    project = child(encoding, "projectDesc")
    child(project, "p", "DeepSeek (deepseek-flash) and Qwen 4 (qwen/qwen4-max) independently transcribed 235 facing spreads. Their differences were reviewed and applied to a corrected English baseline. The models also attempted an initial spread-level alignment before correction; that alignment was not used for the final section divisions. Astra (openai/gpt-6.3-astra) checked note-marker candidates on 116 pages. English explanatory notes were corrected separately and linked at their printed alerts.")
    child(project, "p", "The corrected English was aligned, letter by letter, to the section hierarchy of phi1017.phi015.perseus-lat2 in a separate pass. DeepSeek and Qwen 4 independently proposed 688 English section boundaries; they agreed on 681. Qwen's placement was selected after comparison with the Latin at all seven disputed boundaries. The canonical Latin supplies the citation structure and alignment reference, not the source of Gummere's English wording.")
    child(project, "p", "Recorded charges for successful saved model calls were USD 10.14661171260 for Qwen transcription, USD 3.49475278680 for Qwen's preliminary spread alignment, USD 1.56530951280 for Qwen's final section alignment, and USD 4.72960026 for Astra note-marker recovery: USD 19.93627427220 in reported charges. DeepSeek usage logs contain token counts but no charge amounts; failed or retried calls without saved cost records may add charges. This figure is therefore a documented subtotal, not a complete bill. TEI assembly and the cached alignment rebuild made no additional model calls.")
    editorial = child(encoding, "editorialDecl")
    child(editorial, "p", f"Printed page breaks are retained. The {note_count} explanatory notes are contained in this TEI file and linked by {alert_count} printed alerts; {low_count} notes retain low certainty because only one model supplied their text. Letter and section numbers mirror the canonical Latin hierarchy.")
    volume_one = etree.parse(str(WORK_DIR / "phi1017.phi015.gummere1917-eng1.xml"))
    for refs in volume_one.xpath("/tei:TEI/tei:teiHeader/tei:encodingDesc/tei:refsDecl", namespaces=NS):
        encoding.append(deepcopy(refs))
    profile = child(header, "profileDesc")
    usage = child(profile, "langUsage")
    child(usage, "language", "English", ident="eng")
    revision = child(header, "revisionDesc")
    child(revision, "change", "Applied reviewed transcription decisions, aligned all 715 English sections to the canonical Latin citations, selected Qwen at the seven disputed boundaries, and integrated explanatory footnotes.", when="2026-12-28", who="#gcrane")


def integrate_notes(tree, notes_tree):
    root = tree.getroot()
    notes = {
        note.get(f"{{{XML}}}id"): note
        for note in notes_tree.xpath("//tei:note[@xml:id]", namespaces=NS)
    }
    refs = root.xpath("//tei:ref[@type='footnote-alert']", namespaces=NS)
    used = Counter()
    for ref in refs:
        note_id = (ref.get("target") or "").split("#")[-1]
        if note_id not in notes:
            raise ValueError(f"Unresolved explanatory note: {note_id}")
        ref.set("target", f"#{note_id}")
        if used[note_id] == 0:
            section = ref.xpath("ancestor::tei:div[@subtype='section'][1]", namespaces=NS)
            embedded = deepcopy(notes[note_id])
            embedded.set("place", "bottom")
            if len(section) == 1:
                section[0].append(embedded)
            else:
                # Six printed title notes attach to letter headings, which
                # precede the first numbered section.
                letter = ref.xpath("ancestor::tei:div[@subtype='letter'][1]", namespaces=NS)
                if len(letter) != 1 or ref.getparent().tag != q("head"):
                    raise ValueError(f"Alert {note_id} is outside a section or letter heading")
                letter[0].insert(1, embedded)
        used[note_id] += 1
    if set(used) != set(notes):
        raise ValueError(f"Unreferenced notes: {sorted(set(notes) - set(used))[:5]}")
    return len(notes), sum(note.get("cert") == "low" for note in notes.values()), len(refs)


def remove_empty_fragments(tree):
    for name in ("p", "l"):
        for element in tree.xpath(f"//tei:{name}[not(normalize-space()) and not(*)]", namespaces=NS):
            if element.tail and element.tail.strip():
                raise ValueError(f"Cannot remove empty {name} with nonblank tail")
            element.getparent().remove(element)


def validate(tree, notes: int, alerts: int):
    root = tree.getroot()
    text = root.find(q("text"))
    if text is None:
        raise ValueError("Missing TEI text")
    books = tree.xpath("//tei:div[@subtype='book']", namespaces=NS)
    letters = tree.xpath("//tei:div[@subtype='letter']", namespaces=NS)
    sections = tree.xpath("//tei:div[@subtype='section']", namespaces=NS)
    if (len(books), len(letters), len(sections)) != (6, 27, 715):
        raise ValueError("Unexpected book, letter, or section count")
    ids = tree.xpath("//tei:note/@xml:id", namespaces=NS)
    targets = tree.xpath("//tei:ref[@type='footnote-alert']/@target", namespaces=NS)
    if len(ids) != notes or len(ids) != len(set(ids)) or len(targets) != alerts:
        raise ValueError("Note or alert count changed")
    if {target.lstrip("#") for target in targets} != set(ids):
        raise ValueError("An alert does not resolve to an embedded note")
    if tree.xpath("//tei:p[not(normalize-space()) and not(*)] | //tei:l[not(normalize-space()) and not(*)]", namespaces=NS):
        raise ValueError("Empty paragraph or verse fragment remains")
    if len(root.xpath(".//tei:pb", namespaces=NS)) != 256:
        raise ValueError("Printed page break count changed")


def install(aligned: Path, notes: Path):
    tree = etree.parse(str(aligned))
    notes_tree = etree.parse(str(notes))
    note_count, low_count, alert_count = integrate_notes(tree, notes_tree)
    remove_empty_fragments(tree)
    replace_header(tree, note_count, low_count, alert_count)
    validate(tree, note_count, alert_count)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    VOLUME_DIR.mkdir(parents=True, exist_ok=True)
    for target in (WORK_DIR / VERSION, VOLUME_DIR / "gummere.seneca-letters-volume2.1920.xml"):
        tree.write(str(target), encoding="utf-8", xml_declaration=True, pretty_print=True)
        etree.parse(str(target))
        print(target)
    cts_file = WORK_DIR / "__cts__.xml"
    cts = etree.parse(str(cts_file))
    work = cts.getroot()
    existing = work.xpath("./ti:translation[@urn=$urn]", namespaces=NS, urn=URN)
    if existing:
        work.remove(existing[0])
    trans = etree.SubElement(work, f"{{{CTS}}}translation", urn=URN, workUrn="urn:cts:latinLit:phi1017.phi015")
    trans.set(f"{{{XML}}}lang", "eng")
    label = etree.SubElement(trans, f"{{{CTS}}}label")
    label.set(f"{{{XML}}}lang", "eng")
    label.text = "Moral Letters to Lucilius, Volume II"
    description = etree.SubElement(trans, f"{{{CTS}}}description")
    description.set(f"{{{XML}}}lang", "eng")
    description.text = "Seneca, Lucius Annaeus. Ad Lucilium Epistulae Morales, Volume II, Letters LXVI–XCII. Richard Mott Gummere, translator. London: William Heinemann; New York: G. P. Putnam's Sons, 1920. Corrected English transcription aligned to the canonical Latin section hierarchy; explanatory notes included."
    cts.write(str(cts_file), encoding="utf-8", xml_declaration=True, pretty_print=True)
    print(cts_file)
    print(f"Installed 27 letters, 715 sections, {note_count} notes, {alert_count} alerts, 256 page breaks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aligned", type=Path, default=DEFAULT_RUN / "section_alignment_clean/outputs/seneca-letters02-gummere1920-sectioned-reviewed.xml")
    parser.add_argument("--notes", type=Path, default=DEFAULT_RUN / "outputs/seneca-letters02-gummere1920-english-notes-baseline.xml")
    args = parser.parse_args()
    install(args.aligned, args.notes)


if __name__ == "__main__":
    main()
