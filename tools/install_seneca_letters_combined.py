#!/usr/bin/env python3
"""Build the single Gummere translation from the three reviewed volume texts."""

from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import json
import re
import subprocess

from lxml import etree as ET
from seneca_letters_verse import apply as apply_verse_overrides


REPO = Path(__file__).resolve().parents[1]
WORK = REPO / "data/phi1017/phi015"
DEPRECATED = REPO / "deprecated/data/phi1017/phi015"
SOURCE = REPO / "sources/volumes/gummere"
VOLUMES = [
    (WORK / "phi1017.phi015.gummere1917-eng1.xml", "1"),
    (WORK / "phi1017.phi015.gummere1920-eng2.xml", "2"),
    (SOURCE / "gummere.seneca-letters-volume3.1925-sectioned-reviewed.xml", "3"),
]
OUT = WORK / "phi1017.phi015.gummere1917to1925-eng1.xml"
URN = "urn:cts:latinLit:phi1017.phi015.gummere1917to1925-eng1"
T = "{http://www.tei-c.org/ns/1.0}"
XML = "{http://www.w3.org/XML/1998/namespace}"
NS = {"t": T[1:-1]}
SUPERS = str.maketrans("ᵃᵇᶜᵈᵉᶠᵍ¹²³⁴⁵⁶⁷⁸⁹⁰", "abcdefg1234567890")
HATHI = {
    "1": "osu.32435076587302",
    "2": "osu.32435076587203",
    "3": "osu.32435076586890",
}
PDF_SEQUENCE_OFFSET = {"2": 14, "3": 22}
VOLUME1_SCAN = Path("/Users/gcrane/Downloads/seneca-letters01-L075.pdf")
VOLUME1_PAGE_MAP = SOURCE / "review/seneca-letters01-page-starts.json"


def marker(value):
    return str(value or "").translate(SUPERS).strip().lower()


def norm(value):
    return re.sub(r"\s+", " ", value or "").strip()


def source_tree(path, volume):
    if not path.exists() and volume in ("1", "2"):
        path = DEPRECATED / path.name
    return ET.parse(str(path))


def add_volume1_page_breaks(tree):
    """Locate each English scan page by exact consecutive words in the TEI text."""
    if tree.xpath('//t:pb', namespaces=NS):
        raise ValueError("Volume I unexpectedly already has page breaks")
    if not VOLUME1_SCAN.exists() and not VOLUME1_PAGE_MAP.exists():
        raise FileNotFoundError(VOLUME1_SCAN)
    body = tree.xpath('//t:body', namespaces=NS)[0]
    tokens = []
    token_refs = []
    first_in_letter = {}

    def add_chunk(owner, attr):
        value = getattr(owner, attr) or ""
        for match in re.finditer(r"[a-z]+", value.lower()):
            i = len(tokens)
            tokens.append(match.group())
            token_refs.append((owner, attr, match.start()))
            letter = owner.xpath('ancestor-or-self::t:div[@subtype="letter"][1]', namespaces=NS)
            if letter and letter[0] not in first_in_letter:
                first_in_letter[letter[0]] = i

    def walk(el):
        if el.tag in (T + "note", T + "head"):
            return
        add_chunk(el, "text")
        for child in el:
            walk(child)
            add_chunk(child, "tail")

    walk(body)
    index = defaultdict(list)
    for i in range(len(tokens) - 3):
        index[tuple(tokens[i : i + 4])].append(i)
    matches = []
    if VOLUME1_PAGE_MAP.exists():
        entries = json.loads(VOLUME1_PAGE_MAP.read_text())["pages"]
        for entry in entries:
            page, i, witness = entry["page"], entry["token_index"], entry["witness"]
            if tokens[i : i + 4] != witness:
                raise ValueError(f"Volume I page {page} anchor changed")
            matches.append((page, i))
    else:
        last = 0
        for pdf_page in range(25, 482, 2):
            printed_page = pdf_page - 22
            result = subprocess.run(
                ["pdftotext", "-f", str(pdf_page), "-l", str(pdf_page), "-layout", str(VOLUME1_SCAN), "-"],
                check=True, capture_output=True, text=True,
            )
            ocr = re.findall(r"[a-z]+", result.stdout.lower())
            candidates = [
                (j, i)
                for j in range(min(len(ocr) - 3, 150))
                for i in index.get(tuple(ocr[j : j + 4]), [])
                if i >= last - 30
            ]
            if not candidates:
                raise ValueError(f"Cannot locate English printed page {printed_page}")
            j, i = min(candidates, key=lambda pair: pair)
            if j > 15 or (matches and not 150 <= i - last <= 450):
                raise ValueError(f"Uncertain English printed page {printed_page}: OCR word {j}, TEI word {i}")
            matches.append((printed_page, i))
            last = i
        VOLUME1_PAGE_MAP.write_text(json.dumps({"source_scan": VOLUME1_SCAN.name, "pages": [
            {"page": page, "token_index": i, "witness": tokens[i : i + 4]} for page, i in matches
        ]}, ensure_ascii=False, indent=2) + "\n")
    if len(matches) != 229:
        raise ValueError("Unexpected Volume I page count")
    for printed_page, i in reversed(matches):
        owner, attr, start = token_refs[i]
        pb = ET.Element(T + "pb", n=f"1.{printed_page}")
        letter = owner.xpath('ancestor-or-self::t:div[@subtype="letter"][1]', namespaces=NS)
        if letter and first_in_letter.get(letter[0]) == i:
            letter[0].insert(0, pb)
            continue
        original = getattr(owner, attr) or ""
        setattr(owner, attr, original[:start])
        pb.tail = original[start:]
        if attr == "text":
            owner.insert(0, pb)
        else:
            owner.addnext(pb)
    return len(matches)


def add_note_text(note, row, value):
    lines = [x.strip() for x in value.splitlines() if x.strip()]
    if row["id"] in ("loeb-notes-0152-004", "loeb-notes-0176-007") and len(lines) >= 3:
        cit = ET.SubElement(note, T + "cit")
        ET.SubElement(cit, T + "bibl").text = lines[0]
        quote = ET.SubElement(cit, T + "quote")
        for line in lines[1:3]:
            ET.SubElement(quote, T + "l").text = line
        if len(lines) > 3:
            ET.SubElement(note, T + "p").text = " ".join(lines[3:])
    else:
        ET.SubElement(note, T + "p").text = norm(value)


def integrate_volume3_notes(tree):
    catalog = json.loads((SOURCE / "review/seneca-letters03-notes-catalog.json").read_text())
    decisions = json.loads((SOURCE / "review/seneca-letters03-note-decisions.json").read_text())["decisions"]
    groups = defaultdict(list)
    scan_choice = {
        "loeb-notes-0286-006": "deepseek",
        "loeb-notes-0286-007": "deepseek",
        "loeb-notes-0372-002": "deepseek",
        "loeb-notes-0390-002": "qwen",
        "loeb-notes-0410-006": "qwen",
    }
    for row in catalog["records"]:
        if row.get("kind") != "notes" or row.get("side") != "translation":
            continue
        if row["id"] == "loeb-notes-0348-002":
            continue  # Printed p. 349 has no alert; the user rejected this proposal.
        data = decisions.get(row["id"], {}).get("selected_data")
        if not data:
            choice = scan_choice.get(row["id"], "deepseek")
            data = row.get(choice + "_data") or row.get("qwen_data")
        if not data:
            raise ValueError("No note text for " + row["id"])
        page = int(data["alert_printed_page"])
        m = marker(data["marker"])
        if m == "unnumbered":
            m = "b"  # This is the continued note on printed p. 191.
        groups[(page, m)].append((row, data["text"].strip()))

    refs = defaultdict(list)
    for ref in tree.xpath('//t:ref[@type="footnote-alert"]', namespaces=NS):
        page = ref.xpath("preceding::t:pb[1]", namespaces=NS)
        if not page:
            raise ValueError("Alert before first printed page break")
        key = (int(page[0].get("n")), marker(ref.get("n")))
        if key == (349, "a"):
            parent = ref.getparent()
            idx = parent.index(ref)
            if ref.tail:
                if idx:
                    parent[idx - 1].tail = (parent[idx - 1].tail or "") + ref.tail
                else:
                    parent.text = (parent.text or "") + ref.tail
            parent.remove(ref)
            continue
        refs[key].append(ref)
    if set(refs) != set(groups):
        raise ValueError(f"Note/alert mismatch: without notes={sorted(set(refs)-set(groups))}; without alerts={sorted(set(groups)-set(refs))}")

    for key, occurrences in refs.items():
        page, m = key
        rows = groups[key]
        pieces = []
        for row, value in rows:
            if any(norm(value) == norm(old) or norm(value) in norm(old) for _, old in pieces):
                continue
            pieces.append((row, value))
        # The page-191 unnumbered note is a continuation of the preceding b note.
        if key == (191, "b"):
            pieces.sort(key=lambda pair: pair[0]["id"])
        note_id = f"en-v3-p{page:04d}-{m}"
        for ref in occurrences:
            ref.set("target", "#" + note_id)
        note = ET.Element(T + "note", {"type": "footnote", "n": m, "place": "bottom"})
        note.set(XML + "id", note_id)
        for row, value in pieces:
            add_note_text(note, row, value)
        container = occurrences[0].xpath('ancestor::t:div[@subtype="section"][1]', namespaces=NS)
        if not container:
            container = occurrences[0].xpath('ancestor::t:div[@subtype="letter"][1]', namespaces=NS)
        container[0].append(note)
    return len(groups), len(refs)


def make_header():
    header = ET.Element(T + "teiHeader")
    file_desc = ET.SubElement(header, T + "fileDesc")
    title_stmt = ET.SubElement(file_desc, T + "titleStmt")
    ET.SubElement(title_stmt, T + "title", type="uniform").text = "Ad Lucilium Epistulae Morales"
    ET.SubElement(title_stmt, T + "title", type="main").text = "Moral Letters to Lucilius: Gummere's English translation, Volumes I–III"
    ET.SubElement(title_stmt, T + "author").text = "Lucius Annaeus Seneca"
    resp = ET.SubElement(title_stmt, T + "respStmt")
    ET.SubElement(resp, T + "resp").text = "English translation"
    ET.SubElement(resp, T + "name").text = "Richard Mott Gummere"
    resp = ET.SubElement(title_stmt, T + "respStmt")
    ET.SubElement(resp, T + "resp").text = "TEI conversion, correction review, and section alignment"
    ET.SubElement(resp, T + "name").text = "Gregory Crane"
    ET.SubElement(ET.SubElement(file_desc, T + "editionStmt"), T + "edition", n="gummere1917to1925-eng1").text = "Combined corrected English translation, letters 1–124"
    pub = ET.SubElement(file_desc, T + "publicationStmt")
    ET.SubElement(pub, T + "publisher").text = "Open Greek and Latin"
    ET.SubElement(pub, T + "date", when="2026-12-29").text = "2026-12-29"
    ET.SubElement(pub, T + "idno", type="CTS-URN").text = URN
    ET.SubElement(ET.SubElement(pub, T + "availability"), T + "p").text = "Gummere's 1917–1925 translation is in the public domain in the United States."
    source = ET.SubElement(file_desc, T + "sourceDesc")
    for volume, year, letters in (("1", "1917", "I–LXV"), ("2", "1920", "LXVI–XCII"), ("3", "1925", "XCIII–CXXIV")):
        bibl = ET.SubElement(source, T + "biblStruct")
        bibl.set(XML + "id", "source-v" + volume)
        monogr = ET.SubElement(bibl, T + "monogr")
        ET.SubElement(monogr, T + "author").text = "Lucius Annaeus Seneca"
        ET.SubElement(monogr, T + "title", level="m").text = f"Ad Lucilium Epistulae Morales, Volume {volume}, Letters {letters}"
        rs = ET.SubElement(monogr, T + "respStmt")
        ET.SubElement(rs, T + "resp").text = "Translated by"
        ET.SubElement(rs, T + "name").text = "Richard Mott Gummere"
        imprint = ET.SubElement(monogr, T + "imprint")
        ET.SubElement(imprint, T + "pubPlace").text = "London; New York"
        ET.SubElement(imprint, T + "publisher").text = "William Heinemann; G. P. Putnam's Sons"
        ET.SubElement(imprint, T + "date", when=year).text = year
        ET.SubElement(bibl, T + "ref", target="https://babel.hathitrust.org/cgi/pt?id=" + HATHI[volume]).text = "HathiTrust digital scan"
    encoding = ET.SubElement(header, T + "encodingDesc")
    project = ET.SubElement(encoding, T + "projectDesc")
    paragraphs = [
        "Volume I (letters 1–65) was converted from the corrected public-domain Markdown transcription maintained by vim-voom/Seneca and based on Wikisource. Its 725 sections were checked against the canonical Latin hierarchy. The 229 English printed-page starts were located against the local scan by exact four-word sequences, in monotonic order; each match begins within the first 15 OCR words and consecutive pages are 150–450 TEI words apart. This project made no model calls for that conversion and has no upstream model-cost record. The wording has not been independently proofread page by page against the scan.",
        "For Volume II (letters 66–92), DeepSeek (deepseek-flash) and Qwen 4 (qwen/qwen4-max) independently transcribed 235 facing spreads. Human decisions were applied to the corrected English and explanatory notes; Astra checked note-marker candidates on 116 pages. In a separate pass, both models aligned the corrected English to the 715 canonical Latin sections. They agreed at 681 of 688 proposed boundaries; Qwen was selected at seven reviewed differences. The canonical Latin is the citation and alignment reference, not the historical source of Gummere's wording.",
        "For Volume III (letters 93–124), DeepSeek and Qwen 4 independently transcribed 224 facing spreads. Human correction decisions were applied before a separate, letter-by-letter alignment to the 701 canonical Latin sections. Both models agreed at 663 boundaries; Qwen was selected at six reviewed disagreements. English explanatory notes and printed note alerts were joined after section alignment. The canonical Latin is the citation and alignment reference, not the historical source of Gummere's wording.",
        "Recorded Volume II Qwen and Astra charges for saved successful calls total USD 19.93627427220. Estimated DeepSeek charges for saved successful calls are about USD 2.07, using the published deepseek-flash off-peak token rates on 2026-12-29. Recorded Volume III Qwen charges for saved calls total USD 12.627053307; estimated DeepSeek charges are about USD 0.68 on the same basis. These are documented subtotals and estimates, not complete bills: failed, retried, or unsaved calls may add cost. Local TEI assembly and cached rebuilds made no further model calls.",
    ]
    for paragraph in paragraphs:
        ET.SubElement(project, T + "p").text = paragraph
    editorial = ET.SubElement(encoding, T + "editorialDecl")
    ET.SubElement(editorial, T + "p").text = "The single CTS text follows the canonical Latin book, letter, and section hierarchy. Volume milestones mark the source-volume transition. Printed page breaks have volume-qualified numbers (for example, 2.44). Volume I breaks were matched to OCR from its local scan; Volumes II and III also link to the corresponding HathiTrust scan. Explanatory footnotes are embedded at their first alert and linked by ref targets."
    ET.SubElement(editorial, T + "p").text = "Displayed quotations from poetry are encoded as quote elements with one l element per printed English line. A separate scan-based audit restored verse lineation flattened in the Volume I source and missed by the Volume III transcription. The canonical Perseus Latin and the two independent model transcriptions served as finding aids; the printed Gummere pages determined the English line breaks."
    # Preserve the tested CTS citation paths from Volume I.
    original = source_tree(VOLUMES[0][0], "1")
    for decl in original.xpath('//t:encodingDesc/t:refsDecl', namespaces=NS):
        encoding.append(deepcopy(decl))
    rev = ET.SubElement(header, T + "revisionDesc")
    ET.SubElement(rev, T + "change", when="2026-12-29").text = "Combined reviewed Volume I–III English texts into one CTS translation with section alignment and volume milestones."
    ET.SubElement(rev, T + "change", when="2026-12-29").text = "Audited quoted poetry against the three printed volumes, canonical Latin, and independent model transcriptions; restored missed quote and verse-line markup."
    return header


def main():
    trees = [source_tree(path, volume) for path, volume in VOLUMES]
    volume1_pages = add_volume1_page_breaks(trees[0])
    note_count, alert_keys = integrate_volume3_notes(trees[2])
    root = ET.Element(T + "TEI", nsmap={None: NS["t"]})
    root.set(XML + "lang", "eng")
    root.append(make_header())
    text = ET.SubElement(root, T + "text")
    text.set(XML + "lang", "eng")
    body = ET.SubElement(text, T + "body", n=URN)
    body.set(XML + "lang", "eng")
    body.set(XML + "base", URN)
    whole = ET.SubElement(body, T + "div", type="translation", n=URN)
    whole.set(XML + "lang", "eng")
    books = {}
    for index, ((_, volume), tree) in enumerate(zip(VOLUMES, trees)):
        old_whole = tree.xpath('//t:body/t:div[@type="translation"]', namespaces=NS)[0]
        for pb in old_whole.xpath('.//t:pb', namespaces=NS):
            printed = int(pb.get("n").split(".")[-1])
            pb.set("n", f"{volume}.{printed}")
            if volume in PDF_SEQUENCE_OFFSET:
                sequence = printed + PDF_SEQUENCE_OFFSET[volume]
                pb.set("facs", f"https://babel.hathitrust.org/cgi/pt?id={HATHI[volume]}&view=1up&seq={sequence}")
        for book in list(old_whole):
            if book.tag != T + "div":
                continue
            book_n = book.get("n")
            if book_n not in books:
                books[book_n] = ET.Element(T + "div", attrib=dict(book.attrib))
                whole.append(books[book_n])
            for letter in list(book):
                if letter.tag != T + "div":
                    continue
                if (volume, letter.get("n")) in (("1", "1"), ("2", "66"), ("3", "93")):
                    ET.SubElement(books[book_n], T + "milestone", unit="volume", n=volume, corresp="#source-v" + volume)
                books[book_n].append(letter)

    verse_count = apply_verse_overrides(root)
    # Every volume-III alert must resolve, and all XML IDs must be unique.
    ids = [x.get(XML + "id") for x in root.xpath('//*[@xml:id]', namespaces={"xml": XML[1:-1]})]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate xml:id in combined TEI")
    id_set = set(ids)
    for ref in root.xpath('//t:ref[@type="footnote-alert"]', namespaces=NS):
        if ref.get("target", "").lstrip("#") not in id_set:
            raise ValueError("Unresolved footnote alert " + ET.tostring(ref, encoding="unicode"))
    letters = root.xpath('//t:div[@subtype="letter"]', namespaces=NS)
    sections = root.xpath('//t:div[@subtype="section"]', namespaces=NS)
    if (len(letters), len(sections), len(books)) != (124, 2141, 17):
        raise ValueError(f"Unexpected hierarchy: {len(books)} books, {len(letters)} letters, {len(sections)} sections")
    if len({x.get("n") for x in letters}) != 124:
        raise ValueError("Duplicate or missing letter number")
    if note_count != 307:
        raise ValueError(f"Unexpected volume III note count {note_count}")
    OUT.write_bytes(ET.tostring(root, encoding="UTF-8", xml_declaration=True, pretty_print=True))
    cts_path = WORK / "__cts__.xml"
    cts = ET.parse(str(cts_path))
    cts_root = cts.getroot()
    cts_ns = "{http://chs.harvard.edu/xmlns/cts}"
    for old in list(cts_root):
        if old.tag == cts_ns + "translation" and old.get("urn", "").endswith(("gummere1917-eng1", "gummere1920-eng2")):
            cts_root.remove(old)
    for old in list(cts_root):
        if old.tag == cts_ns + "translation" and old.get("urn", "").endswith(("gummere1917-1925-eng1", "gummere1917to1925-eng1")):
            cts_root.remove(old)
    entry = ET.SubElement(cts_root, cts_ns + "translation", urn=URN, workUrn="urn:cts:latinLit:phi1017.phi015")
    entry.set(XML + "lang", "eng")
    label = ET.SubElement(entry, cts_ns + "label")
    label.set(XML + "lang", "eng")
    label.text = "Moral Letters to Lucilius, Volumes I–III"
    description = ET.SubElement(entry, cts_ns + "description")
    description.set(XML + "lang", "eng")
    description.text = "Seneca, Ad Lucilium Epistulae Morales, letters 1–124, translated by Richard Mott Gummere (1917, 1920, 1925). Combined corrected English TEI with canonical book, letter, and section citations, volume milestones, printed page breaks for Volumes II–III, and explanatory notes."
    cts_path.write_bytes(ET.tostring(cts, encoding="UTF-8", xml_declaration=True, pretty_print=True))
    DEPRECATED.mkdir(parents=True, exist_ok=True)
    for path, volume in VOLUMES[:2]:
        if path.exists():
            path.rename(DEPRECATED / path.name)
    print(f"Built {OUT}: {len(books)} books, {len(letters)} letters, {len(sections)} sections; {volume1_pages} Volume I pages; {note_count} Volume III notes and {alert_keys} alert keys; {verse_count} verse overrides")


if __name__ == "__main__":
    main()
