#!/usr/bin/env python3
"""Build Gummere's English Seneca Letters 1-65 as CTS-compatible TEI.

The input is the corrected public-domain Markdown transcription maintained at
https://github.com/vim-voom/Seneca.  Letter and section divisions are checked
against the canonical Latin phi1017.phi015 text before output is written.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from lxml import etree


TEI = "http://www.tei-c.org/ns/1.0"
XML = "http://www.w3.org/XML/1998/namespace"
NS = {"tei": TEI}
URN = "urn:cts:latinLit:phi1017.phi015.gummere1917-eng1"
LETTER_HEADER = re.compile(r"^# (\d+)\. (.+)$", re.MULTILINE)
SECTION_START = re.compile(r"^\s*\((\d+)\)\s+(.*)$")
FOOTNOTE_START = re.compile(r"^\[\^([^]]+)\]:\s*(.*)$")
INLINE = re.compile(r"(\[\^[^]]+\]|\*[^*]+\*)")


def qname(local: str) -> str:
    return f"{{{TEI}}}{local}"


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).replace(" -- ", " — ")


def append_text(parent: etree._Element, text: str) -> None:
    if not text:
        return
    if len(parent):
        parent[-1].tail = (parent[-1].tail or "") + text
    else:
        parent.text = (parent.text or "") + text


def append_inline(parent: etree._Element, text: str, notes: dict[str, str]) -> None:
    """Convert emphasis and Markdown footnotes while preserving prose."""
    pos = 0
    for match in INLINE.finditer(normalize_text(text)):
        append_text(parent, normalize_text(text)[pos : match.start()])
        token = match.group(0)
        if token.startswith("[^" ):
            key = token[2:-1]
            note = etree.SubElement(parent, qname("note"), type="footnote", place="bottom", n=key)
            note.set(f"{{{XML}}}id", f"fn-{key}")
            note.text = notes.get(key, f"[Missing footnote {key}]")
        else:
            hi = etree.SubElement(parent, qname("hi"), rend="italic")
            hi.text = token[1:-1]
        pos = match.end()
    append_text(parent, normalize_text(text)[pos:])


def parse_footnotes(text: str) -> dict[str, str]:
    notes: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        match = FOOTNOTE_START.match(raw)
        if match:
            current = match.group(1)
            notes[current] = [match.group(2)]
        elif current and raw.strip() and not set(raw.strip()) == {"-"}:
            notes[current].append(raw.strip())
    return {key: normalize_text(" ".join(lines)) for key, lines in notes.items()}


def parse_sections(text: str) -> tuple[list[str], dict[int, list[list[str]]]]:
    """Return pre-section salutation lines and section paragraph blocks."""
    preface: list[str] = []
    sections: dict[int, list[list[str]]] = {}
    section: int | None = None
    block: list[str] = []

    def flush() -> None:
        nonlocal block
        if section is not None and block:
            sections[section].append(block)
        block = []

    for raw in text.splitlines():
        if re.fullmatch(r"Letter [IVXLCDM]+", raw.strip()):
            continue
        match = SECTION_START.match(raw)
        if match:
            flush()
            section = int(match.group(1))
            sections.setdefault(section, [])
            block = [match.group(2)] if match.group(2).strip() else []
        elif section is None:
            if raw.strip():
                preface.append(raw.strip())
        elif raw.strip():
            block.append(raw)
        else:
            flush()
    flush()
    return preface, sections


def parse_markdown(path: Path) -> dict[int, dict]:
    text = path.read_text(encoding="utf-8")
    headers = list(LETTER_HEADER.finditer(text))
    letters: dict[int, dict] = {}
    for index, header in enumerate(headers):
        number = int(header.group(1))
        if number > 65:
            break
        end = headers[index + 1].start() if index + 1 < len(headers) else len(text)
        chunk = text[header.end() : end]
        body, _, footnotes = chunk.partition("\n## FOOTNOTES")
        preface, sections = parse_sections(body)
        letters[number] = {
            "title": header.group(2).strip(),
            "preface": preface,
            "sections": sections,
            "notes": parse_footnotes(footnotes),
        }
    if sorted(letters) != list(range(1, 66)):
        raise ValueError(f"Expected letters 1-65; found {sorted(letters)}")
    return letters


def latin_hierarchy(path: Path) -> tuple[dict[int, str], dict[int, list[int]]]:
    tree = etree.parse(str(path))
    book_for_letter: dict[int, str] = {}
    sections: dict[int, list[int]] = {}
    for book in tree.xpath("//tei:div[@subtype='book']", namespaces=NS):
        for letter in book.xpath("./tei:div[@subtype='letter']", namespaces=NS):
            number = int(letter.get("n"))
            if number > 65:
                continue
            book_for_letter[number] = book.get("n")
            sections[number] = [
                int(value)
                for value in letter.xpath("./tei:div[@subtype='section']/@n", namespaces=NS)
            ]
    return book_for_letter, sections


def add_refs_decl(encoding: etree._Element) -> None:
    refs = etree.SubElement(encoding, qname("refsDecl"), n="CTS")
    patterns = [
        ("section", r"(\w+)\.(\w+)\.(\w+)", "#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1']/tei:div[@n='$2']/tei:div[@n='$3'])", "book, letter, and section"),
        ("letter", r"(\w+)\.(\w+)", "#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1']/tei:div[@n='$2'])", "book and letter"),
        ("book", r"(\w+)", "#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1'])", "book"),
    ]
    for unit, match, replacement, description in patterns:
        pattern = etree.SubElement(refs, qname("cRefPattern"), n=unit, matchPattern=match, replacementPattern=replacement)
        etree.SubElement(pattern, qname("p")).text = f"This pointer pattern extracts {description}."
    refs2 = etree.SubElement(encoding, qname("refsDecl"))
    refs2.set(f"{{{XML}}}id", "CTS")
    top = etree.SubElement(refs2, qname("citeStructure"), match="/TEI/text/body", use="@xml:base")
    book = etree.SubElement(top, qname("citeStructure"), unit="book", delim=":", match="div/div[@subtype='book']", use="@n")
    letter = etree.SubElement(book, qname("citeStructure"), unit="letter", delim=".", match="div[@subtype='letter']", use="@n")
    etree.SubElement(letter, qname("citeStructure"), unit="section", delim=".", match="div[@subtype='section']", use="@n")


def build(markdown: Path, latin: Path, output: Path) -> None:
    letters = parse_markdown(markdown)
    book_for_letter, latin_sections = latin_hierarchy(latin)
    for number, letter in letters.items():
        actual = sorted(letter["sections"])
        expected = latin_sections[number]
        if actual != expected:
            raise ValueError(f"Letter {number}: English sections {actual}; Latin sections {expected}")

    root = etree.Element(qname("TEI"), nsmap={None: TEI})
    root.set(f"{{{XML}}}lang", "eng")
    header = etree.SubElement(root, qname("teiHeader"))
    file_desc = etree.SubElement(header, qname("fileDesc"))
    title_stmt = etree.SubElement(file_desc, qname("titleStmt"))
    etree.SubElement(title_stmt, qname("title"), type="uniform").text = "Ad Lucilium Epistulae Morales"
    etree.SubElement(title_stmt, qname("title"), type="main").text = "Moral Letters to Lucilius, Volume I: Gummere's English translation"
    etree.SubElement(title_stmt, qname("author")).text = "Lucius Annaeus Seneca"
    translator = etree.SubElement(title_stmt, qname("respStmt"))
    translator.set(f"{{{XML}}}id", "gummere")
    etree.SubElement(translator, qname("resp")).text = "Translation"
    etree.SubElement(translator, qname("name")).text = "Richard Mott Gummere"
    digital = etree.SubElement(title_stmt, qname("respStmt"))
    digital.set(f"{{{XML}}}id", "digital-source")
    etree.SubElement(digital, qname("resp")).text = "Corrected digital transcription used as conversion source"
    etree.SubElement(digital, qname("name")).text = "vim-voom/Seneca contributors, based on Wikisource"
    encoding_resp = etree.SubElement(title_stmt, qname("respStmt"))
    encoding_resp.set(f"{{{XML}}}id", "gcrane")
    etree.SubElement(encoding_resp, qname("resp")).text = "TEI conversion and alignment verification"
    etree.SubElement(encoding_resp, qname("name")).text = "Gregory Crane"

    edition_stmt = etree.SubElement(file_desc, qname("editionStmt"))
    etree.SubElement(edition_stmt, qname("edition"), n="gummere1917-eng1").text = "TEI conversion of a corrected digital transcription; letters 1-65"
    publication = etree.SubElement(file_desc, qname("publicationStmt"))
    etree.SubElement(publication, qname("publisher")).text = "Open Greek and Latin"
    etree.SubElement(publication, qname("date"), when="2026-12-25").text = "2026-12-25"
    availability = etree.SubElement(publication, qname("availability"))
    etree.SubElement(availability, qname("p")).text = "Gummere's 1917 translation is in the public domain in the United States. The corrected digital source is distributed under the WTFPL and was based on Wikisource."
    etree.SubElement(publication, qname("idno"), type="CTS-URN").text = URN

    source_desc = etree.SubElement(file_desc, qname("sourceDesc"))
    bibl = etree.SubElement(source_desc, qname("biblStruct"))
    monogr = etree.SubElement(bibl, qname("monogr"))
    etree.SubElement(monogr, qname("author")).text = "Lucius Annaeus Seneca"
    etree.SubElement(monogr, qname("title"), level="m").text = "Ad Lucilium Epistulae Morales, Volume I, Letters I-LXV"
    resp = etree.SubElement(monogr, qname("respStmt"))
    etree.SubElement(resp, qname("resp")).text = "Translated by"
    etree.SubElement(resp, qname("name")).text = "Richard Mott Gummere"
    imprint = etree.SubElement(monogr, qname("imprint"))
    etree.SubElement(imprint, qname("pubPlace")).text = "London; New York"
    etree.SubElement(imprint, qname("publisher")).text = "William Heinemann; G. P. Putnam's Sons"
    etree.SubElement(imprint, qname("date"), when="1917").text = "1917"
    etree.SubElement(bibl, qname("ref"), target="https://archive.org/details/adluciliumepistu01sene").text = "Internet Archive scan"
    etree.SubElement(bibl, qname("ref"), target="https://github.com/vim-voom/Seneca/blob/master/en/Seneca-Epistulae_Morales-en-Gummere.md").text = "Corrected Markdown transcription"

    encoding = etree.SubElement(header, qname("encodingDesc"))
    project = etree.SubElement(encoding, qname("projectDesc"))
    etree.SubElement(project, qname("p")).text = "The English transcription was converted from corrected Markdown and restricted to volume I, letters 1-65. Its 725 numbered sections were checked exhaustively against the corresponding hierarchy in the canonical Latin phi1017.phi015 text."
    etree.SubElement(project, qname("p")).text = "The wording derives from a corrected public-domain transcription based on Wikisource and checked by its maintainer against the Loeb text. This installation has not yet received a new independent page-by-page visual proofread by the Perseus Multitext project."
    editorial = etree.SubElement(encoding, qname("editorialDecl"))
    etree.SubElement(editorial, qname("p")).text = "Markdown emphasis and footnotes are represented as TEI hi and note elements. Double hyphens used for print em dashes in the digital source are normalized to em dashes. Book, letter, and section numbers follow the canonical Latin hierarchy."
    add_refs_decl(encoding)
    profile = etree.SubElement(header, qname("profileDesc"))
    usage = etree.SubElement(profile, qname("langUsage"))
    etree.SubElement(usage, qname("language"), ident="eng").text = "English"
    revision = etree.SubElement(header, qname("revisionDesc"))
    etree.SubElement(revision, qname("change"), when="2026-12-25", who="#gcrane").text = "Converted letters 1-65 to TEI, verified all letter and section divisions against the canonical Latin text, and installed complete transcription provenance."

    text = etree.SubElement(root, qname("text"))
    text.set(f"{{{XML}}}lang", "eng")
    body = etree.SubElement(text, qname("body"), n=URN)
    body.set(f"{{{XML}}}lang", "eng")
    body.set(f"{{{XML}}}base", URN)
    work = etree.SubElement(body, qname("div"), n=URN, type="translation")
    work.set(f"{{{XML}}}lang", "eng")
    etree.SubElement(work, qname("head"), type="work").text = "Moral Letters to Lucilius, Volume I"

    books: dict[str, etree._Element] = {}
    for number in range(1, 66):
        book_number = book_for_letter[number]
        if book_number not in books:
            book = etree.SubElement(work, qname("div"), type="textpart", subtype="book", n=book_number)
            etree.SubElement(book, qname("head"), type="book").text = f"Book {book_number.replace('_', '-')}"
            books[book_number] = book
        letter_data = letters[number]
        letter = etree.SubElement(books[book_number], qname("div"), type="textpart", subtype="letter", n=str(number))
        etree.SubElement(letter, qname("head"), type="letter-title").text = letter_data["title"]
        if letter_data["preface"]:
            opener = etree.SubElement(letter, qname("opener"))
            etree.SubElement(opener, qname("salute")).text = normalize_text(" ".join(letter_data["preface"]))
        for section_number in latin_sections[number]:
            section = etree.SubElement(letter, qname("div"), type="textpart", subtype="section", n=str(section_number))
            blocks = letter_data["sections"][section_number]
            for lines in blocks:
                paragraph = etree.SubElement(section, qname("p"))
                append_inline(paragraph, " ".join(line.strip() for line in lines), letter_data["notes"])

    output.parent.mkdir(parents=True, exist_ok=True)
    tree = etree.ElementTree(root)
    tree.write(str(output), encoding="UTF-8", xml_declaration=True, pretty_print=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", type=Path, required=True)
    parser.add_argument("--latin", type=Path, default=Path("/Users/gcrane/github/canonical-latinLit/data/phi1017/phi015/phi1017.phi015.perseus-lat2.xml"))
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "data/phi1017/phi015/phi1017.phi015.gummere1917-eng1.xml")
    args = parser.parse_args()
    build(args.markdown, args.latin, args.output)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
