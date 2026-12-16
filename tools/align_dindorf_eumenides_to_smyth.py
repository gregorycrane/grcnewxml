#!/usr/bin/env python3
"""Repair and export the Dindorf–Smyth line concordance for Eumenides.

Dindorf's native ``l/@n`` values remain untouched.  ``l/@corresp`` supplies
the canonical Smyth axis and may contain more than one CTS URN when one
Dindorf colon spans several Smyth lines.
"""

from __future__ import annotations

import argparse
import csv
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from lxml import etree


TEI = "http://www.tei-c.org/ns/1.0"
NS = {"tei": TEI}
BASE = "urn:cts:greekLit:tlg0085.tlg007.perseus-grc2"

# Audited against the two complete texts.  Entries absent from this table
# retain their existing (already correct) correspondence.
CORRECTIONS = {
    "138": ("139",),
    "145": ("145", "146"),
    "151": ("151", "152"),
    "255": ("254", "255"),
    "256": ("256", "257"),
    "270": ("270", "271"),
    "273": ("274", "275"),
    "323": ("323", "324"),
    "325": ("325", "326"),
    "327": ("328", "329"),
    "330": ("329", "330"),
    "332": ("332", "333"),
    "336": ("336", "337"),
    "337": ("338", "339"),
    "341": ("341", "342"),
    "342": ("342", "343"),
    "345": ("345", "346"),
    "355": ("355", "356"),
    "356": ("357", "358"),
    "369": ("372", "373"),
    "369a": ("374", "375"),
    "370": ("375",),
    "371": ("376",),
    "375": ("370", "371"),
    "381": ("381", "382"),
    "390": ("389", "390"),
    "491": ("491", "492"),
    "493": ("494", "495"),
    "497": ("497", "498"),
    "500": ("500", "501"),
    "502": ("503", "504"),
    "506": ("506", "507"),
    "511": ("511", "512"),
    "515": ("515", "516"),
    "516": ("517",),
    "517": ("518",),
    "518": ("519",),
    "520": ("520", "521"),
    "525": ("524", "525"),
    "529": ("528", "529", "530"),
    "532": ("533", "534"),
    "540": ("540", "541", "542"),
    "545": ("545", "546"),
    "550": ("550", "551"),
    "556": ("556", "557"),
    "557": ("558", "559"),
    "564": ("564", "565"),
    "788": ("788", "789"),
    "818": ("818", "819"),
    "845": ("845", "846"),
    "877": ("877", "878"),
    "918": ("918", "919"),
    "957": ("956", "957"),
    "960": ("959", "960"),
    "961": ("961", "962"),
    "976": ("976", "977"),
    "980": ("979", "980"),
    "981": ("981", "982"),
    "994": ("994",),
    "997": ("997", "998"),
    "998": ("999", "1000"),
    "999": ("1001", "1002"),
    "1015": ("1015", "1016"),
    "1016": ("1017", "1018"),
    "1020": ("1019", "1020"),
}

# Genuine Dindorf-only material or lacuna markers, not failed alignment.
TARGET_ONLY = {"632a", "664a", "683", "684", "685"}


def line_text(element):
    return " ".join("".join(element.itertext()).split())


def normalized(text):
    text = unicodedata.normalize("NFD", (text or "").casefold().replace("ς", "σ"))
    return "".join(
        char for char in text
        if "\u0370" <= char <= "\u03ff" and not unicodedata.combining(char)
    )


def pointer_labels(value):
    labels = []
    for pointer in (value or "").split():
        if pointer.startswith(BASE + ":"):
            labels.append(pointer.rsplit(":", 1)[-1])
    return tuple(labels)


def natural_label(value):
    match = re.fullmatch(r"(\d+)([a-z]*)", value or "")
    return (int(match.group(1)), match.group(2)) if match else (10**9, value or "")


def update_alignment(dindorf_path, smyth_path, tsv_path):
    parser = etree.XMLParser(remove_blank_text=False)
    dindorf = etree.parse(str(dindorf_path), parser)
    smyth = etree.parse(str(smyth_path), parser)
    smyth_lines = {
        line.get("n"): line
        for line in smyth.xpath("//tei:l[@n]", namespaces=NS)
    }
    missing_targets = sorted(
        {target for targets in CORRECTIONS.values() for target in targets} - set(smyth_lines),
        key=natural_label,
    )
    if missing_targets:
        raise ValueError(f"Smyth targets do not exist: {missing_targets}")

    dindorf_lines = dindorf.xpath("//tei:l[@n]", namespaces=NS)
    by_number = {line.get("n"): line for line in dindorf_lines}
    missing_sources = sorted(set(CORRECTIONS) - set(by_number), key=natural_label)
    if missing_sources:
        raise ValueError(f"Dindorf lines do not exist: {missing_sources}")

    for number, targets in CORRECTIONS.items():
        by_number[number].set("corresp", " ".join(f"{BASE}:{target}" for target in targets))
        by_number[number].attrib.pop("ana", None)
    for number in TARGET_ONLY:
        by_number[number].attrib.pop("corresp", None)

    revision = dindorf.xpath("//tei:revisionDesc", namespaces=NS)
    if revision and not dindorf.xpath(
        "//tei:revisionDesc/tei:change[@when='2026-12-13'][contains(., 'Dindorf–Smyth')]",
        namespaces=NS,
    ):
        change = etree.SubElement(revision[0], f"{{{TEI}}}change", when="2026-12-13")
        change.text = (
            "Corrected the Dindorf–Smyth Eumenides line concordance; "
            "multi-line correspondences now retain every canonical Smyth target."
        )

    dindorf.write(
        str(dindorf_path), encoding="UTF-8", xml_declaration=True, pretty_print=False
    )

    referenced = set()
    rows = []
    for line in dindorf_lines:
        number = line.get("n")
        targets = pointer_labels(line.get("corresp"))
        referenced.update(targets)
        target_text = " ".join(line_text(smyth_lines[target]) for target in targets)
        score = (
            SequenceMatcher(None, normalized(line_text(line)), normalized(target_text)).ratio()
            if targets else 0.0
        )
        kind = "target_only" if not targets else ("merge" if len(targets) > 1 else "match")
        rows.append({
            "base": ",".join(targets),
            "target": number,
            "type": kind,
            "score": f"{score:.3f}" if targets else "",
            "review": "audited" if number in CORRECTIONS else "",
        })
    for number in sorted(set(smyth_lines) - referenced, key=natural_label):
        rows.append({"base": number, "target": "", "type": "base_only", "score": "", "review": ""})

    tsv_path.parent.mkdir(parents=True, exist_ok=True)
    with tsv_path.open("w", encoding="utf-8", newline="") as output:
        output.write("# work: tlg0085.tlg007\n")
        output.write("# base (canonical axis): perseus-grc2\n")
        output.write("# target: dindorf1882-grc2\n")
        output.write("# generated: 2026-12-13  method: audited TEI @corresp concordance\n")
        writer = csv.DictWriter(
            output, fieldnames=("base", "target", "type", "score", "review"),
            delimiter="\t", lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"updated={dindorf_path}")
    print(f"crosswalk={tsv_path}")
    print(f"corrected_or_expanded={len(CORRECTIONS)}")
    print(f"dindorf_lines={len(dindorf_lines)}")
    print(f"smyth_targets_covered={len(referenced)}/{len(smyth_lines)}")


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dindorf", type=Path,
        default=root / "data/tlg0085/tlg007/tlg0085.tlg007.dindorf1882-grc2.xml",
    )
    parser.add_argument(
        "--smyth", type=Path,
        default=Path("/Users/gcrane/github/canonical-greekLit/data/tlg0085/tlg007/"
                     "tlg0085.tlg007.perseus-grc2.xml"),
    )
    parser.add_argument(
        "--tsv", type=Path,
        default=root / "data/tlg0085/tlg007/"
                       "tlg0085.tlg007.dindorf1882-grc2--perseus-grc2.align.tsv",
    )
    args = parser.parse_args()
    update_alignment(args.dindorf, args.smyth, args.tsv)


if __name__ == "__main__":
    main()
