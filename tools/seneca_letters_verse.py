"""Restore printed verse lineation in Gummere's combined Seneca translation.

These overrides were checked against the scans.  The older Volume I source
flattened displayed verse, while some Volume III verse was stored as plain p.
Keep this as a separate assembly step so a rebuild retains the corrections.
"""

import re
from lxml import etree as ET

T = "{http://www.tei-c.org/ns/1.0}"
NS = {"t": T[1:-1]}

# The string before each slash is the last word(s) of the preceding printed line.
# Single-line quotations use an empty list.  Keys are (letter, section, opening).
VOLUME1 = {
    (8, 9, "Still alien"): ["By coveting."],
    (8, 10, "What Chance"): [],
    (8, 10, "The good that"): [],
    (9, 21, "Unblest is"): [],
    (12, 9, "I have lived"): ["Is finished."],
    (18, 12, "Dare, O my friend"): ["And mould"],
    (21, 5, "Blest heroes"): ["The record", "Erased from", "Aeneas' tribe", "That rock", "Shall empire"],
    (24, 21, "Not single"): ["Which takes"],
    (28, 1, "Lands and cities"): [],
    (28, 3, "The priestess"): ["The great god"],
    (31, 11, "And mould"): [],
    (33, 4, "Only the poor"): [],
    (37, 3, "By force"): [],
    (41, 2, "A god doth"): [],
    (48, 11, "Is this the path"): [],
    (49, 7, "Behold the gathering"): ["And weapons"],
    (53, 3, "Prow faced"): [],
    (53, 3, "Anchor plunged"): [],
    (56, 6, "'Twas night"): [],
    (56, 12, "I, whom of yore"): ["Nor Greeks", "Now shake", "Both for my child"],
    (58, 2, "Near Silarus"): ["Of green-clad", "Asilus", "The word is", "And strident", "The terror-stricken"],
    (58, 3, "Great heroes"): ["To"],
    (58, 4, "The other soldiers"): ["With me"],
    (59, 3, "The evil joys"): [],
    (59, 17, "Thou knowest"): ["We spent"],
    (64, 4, "And fretting"): ["Some foam-flecked", "A tawny lion"],
}

# Volume III already retained the printed newlines in these paragraphs.
VOLUME3 = {
    (95, 33, "One needs the rapid"),
    (95, 68, "Straightway the foal"),
    (101, 4, "Graft now thy pears"),
    (101, 11, "Fashion me with"),
    (104, 10, "Have threaded all"),
    (104, 24, "Shapes dread to"),
    (114, 23, "If but the king"),
    (115, 5, "O maiden, words"),
    (115, 13, "The Sun-god’s palace"),
    (115, 13, "Gold was the axle"),
    (115, 14, "Call me a scoundrel"),
    (119, 13, "Dost seek, when"),
    (124, 1, "Full many an ancient"),
}


def _section(root, letter, section):
    found = root.xpath(
        '//t:div[@subtype="letter" and @n=$letter]/t:div[@subtype="section" and @n=$section]',
        namespaces=NS, letter=str(letter), section=str(section),
    )
    if len(found) != 1:
        raise ValueError(f"Missing or duplicate section {letter}.{section}")
    return found[0]


def _find_p(root, letter, section, opening):
    candidates = []
    for p in _section(root, letter, section).xpath('./t:p', namespaces=NS):
        main = ''.join(p.itertext()).strip()
        if main.startswith(opening):
            candidates.append(p)
    if len(candidates) != 1:
        raise ValueError(f"Expected one verse paragraph at {letter}.{section}: {opening!r}; found {len(candidates)}")
    return candidates[0]


def _append_text(quote, line, value):
    """Append mixed content, starting a new l at each printed newline."""
    chunks = value.split('\n')
    for index, chunk in enumerate(chunks):
        if index:
            line = ET.SubElement(quote, T + 'l')
        if len(line):
            line[-1].tail = (line[-1].tail or '') + chunk
        else:
            line.text = (line.text or '') + chunk
    return line


def _to_quote(p, breaks=()):
    parent = p.getparent()
    quote = ET.Element(T + 'quote')
    quote.tail = p.tail
    line = ET.SubElement(quote, T + 'l')
    content = p.text or ''
    for phrase in breaks:
        found = False
        for element, attr in [(p, 'text')] + [(c, 'tail') for c in p]:
            value = content if element is p else (getattr(element, attr) or '')
            match = re.search(r'\s+' + re.escape(phrase) + r'(?!\w)', value)
            if match:
                value = value[:match.start()] + '\n' + value[match.start():].lstrip()
                if element is p:
                    content = value
                else:
                    setattr(element, attr, value)
                found = True
                break
        if not found:
            for child in p:
                if (child.text or '').startswith(phrase):
                    child.set('_verse_newline', '1')
                    found = True
                    break
        if not found:
            raise ValueError(f"Printed verse break {phrase!r} missing in {''.join(p.itertext())!r}")
    line = _append_text(quote, line, content)
    for child in list(p):
        tail = child.tail or ''
        p.remove(child)
        child.tail = None
        if child.get('_verse_newline') == '1':
            del child.attrib['_verse_newline']
            line = ET.SubElement(quote, T + 'l')
        if child.tag == T + 'pb' and not (line.text or '').strip() and not len(line):
            quote.insert(0, child)
        else:
            line.append(child)
        line = _append_text(quote, line, tail)
    for verse_line in quote.findall(T + 'l'):
        if verse_line.text:
            verse_line.text = verse_line.text.lstrip() if len(verse_line) else verse_line.text.strip()
        if len(verse_line) and verse_line[-1].tail:
            verse_line[-1].tail = verse_line[-1].tail.rstrip()
        if not ''.join(verse_line.itertext()).strip():
            quote.remove(verse_line)
    parent.replace(p, quote)
    return quote


def _split_verse_from_prose(root, letter, section, opening, verse, closing):
    """Move one prose-embedded verse line into a quote, keeping its alert."""
    p = _find_p(root, letter, section, opening)
    rendered = ''.join(p.itertext())
    if verse not in rendered:
        raise ValueError(f"Missing embedded verse {letter}.{section}: {verse}")
    first, middle = rendered.split(verse, 1)
    if closing and not middle.startswith(closing):
        raise ValueError(f"Unexpected end of embedded verse {letter}.{section}")
    # This helper is reserved for paragraphs without child elements.
    if len(p):
        raise ValueError(f"Embedded verse has markup at {letter}.{section}")
    before = ET.Element(T + 'p')
    before.text = first
    quote = ET.Element(T + 'quote')
    ET.SubElement(quote, T + 'l').text = verse
    after = ET.Element(T + 'p')
    after.text = middle
    after.tail = p.tail
    parent, index = p.getparent(), p.getparent().index(p)
    parent.remove(p)
    parent.insert(index, before)
    parent.insert(index + 1, quote)
    parent.insert(index + 2, after)


def _split_122_2(root):
    p = _find_p(root, 122, 2, 'Some have reversed')
    pieces = p.text.split('\n')
    if len(pieces) != 4 or len(p) != 2:
        raise ValueError('Unexpected mixed prose and verse in 122.2')
    first_ref, second_ref = list(p)
    leading = ET.Element(T + 'p')
    leading.text = pieces[0] + '\n'
    quote = ET.Element(T + 'quote')
    for verse_line in pieces[1:]:
        ET.SubElement(quote, T + 'l').text = verse_line
    trailing = ET.Element(T + 'p')
    trailing.text = first_ref.tail
    first_ref.tail = None
    quote[-1].append(first_ref)
    end_tail = second_ref.tail
    second_ref.tail = end_tail
    trailing.append(second_ref)
    trailing.tail = p.tail
    parent, index = p.getparent(), p.getparent().index(p)
    parent.remove(p)
    for offset, element in enumerate((leading, quote, trailing)):
        parent.insert(index + offset, element)


def _split_108_9(root):
    p = _find_p(root, 108, 9, 'The poor lack much')
    if len(p) != 2 or not (p[0].tail or '').lstrip().startswith('A greedy man'):
        raise ValueError('Unexpected two quotations in 108.9')
    first_ref, second_ref = list(p)
    second_text = first_ref.tail or ''
    first_ref.tail = None
    p.remove(first_ref)
    p.remove(second_ref)
    q1 = ET.Element(T + 'quote')
    ET.SubElement(q1, T + 'l').text = (p.text or '').strip()
    q1[0].append(first_ref)
    q2 = ET.Element(T + 'quote')
    lines = [x.strip() for x in second_text.splitlines() if x.strip()]
    if len(lines) != 2:
        raise ValueError('Expected two printed lines in 108.9')
    for value in lines:
        ET.SubElement(q2, T + 'l').text = value
    q2[-1].append(second_ref)
    q2.tail = p.tail
    parent, index = p.getparent(), p.getparent().index(p)
    parent.remove(p)
    parent.insert(index, q1)
    parent.insert(index + 1, q2)


def _quote_104_31(root):
    # The preceding "I tell you ..." is prose in the printed edition.
    second = _find_p(root, 104, 31, 'Atreus’ son')
    _to_quote(second)


def _continue_120_20(root):
    section = _section(root, 120, 20)
    quote = section.find(T + 'quote')
    pb = section.find(T + 'pb')
    p = _find_p(root, 120, 20, 'Of good clean salt')
    if quote is None or pb is None:
        raise ValueError('Missing first verse lines or page break in 120.20')
    section.remove(pb)
    quote.append(pb)
    extra = _to_quote(p)
    for child in list(extra):
        extra.remove(child)
        quote.append(child)
    section.remove(extra)


def _split_115_14(root):
    section = _section(root, 115, 14)
    quote = section.find(T + 'quote')
    if quote is None or len(quote.findall(T + 'l')) != 17:
        raise ValueError('Expected 17 printed verse lines in 115.14')
    next_quote = ET.Element(T + 'quote')
    next_quote.tail = quote.tail
    quote.tail = None
    for line in list(quote.findall(T + 'l'))[11:]:
        quote.remove(line)
        next_quote.append(line)
    section.insert(section.index(quote) + 1, next_quote)


def _split_106_8(root):
    p = _find_p(root, 106, 8, 'Nothing but body')
    prefix, lead = (p.text or '').split(' as Lucretius', 1)
    if lead or len(p) != 1 or not prefix.endswith(','):
        raise ValueError('Unexpected Lucretius quotation in 106.8')
    ref = p[0]
    quote = ET.Element(T + 'quote')
    ET.SubElement(quote, T + 'l').text = prefix
    after = ET.Element(T + 'p')
    after.text = ' as Lucretius'
    after.append(ref)
    after.tail = p.tail
    parent, index = p.getparent(), p.getparent().index(p)
    parent.remove(p)
    parent.insert(index, quote)
    parent.insert(index + 1, after)


def _split_86_13(root):
    p = _find_p(root, 86, 13, 'What says Horatius')
    prose, verse_start = (p.text or '').split('“Buccillus', 1)
    if verse_start or len(p) != 1:
        raise ValueError('Unexpected Horace quotation in 86.13')
    ref = p[0]
    verse_end, after_text = (ref.tail or '').split('.”', 1)
    ref.tail = verse_end + '.”'
    before = ET.Element(T + 'p')
    before.text = prose
    quote = ET.Element(T + 'quote')
    line = ET.SubElement(quote, T + 'l')
    line.text = '“Buccillus'
    line.append(ref)
    after = ET.Element(T + 'p')
    after.text = after_text
    after.tail = p.tail
    parent, index = p.getparent(), p.getparent().index(p)
    parent.remove(p)
    for offset, element in enumerate((before, quote, after)):
        parent.insert(index + offset, element)


def _lineate_41_2_note(root):
    notes = _section(root, 41, 2).xpath('./t:quote/t:l/t:note', namespaces=NS)
    if len(notes) != 1:
        raise ValueError('Missing Vergil note in 41.2')
    note = notes[0]
    old = note.text or ''
    first = 'Vergil, *Aeneid*, viii. 352, '
    line1 = 'Hoc nemus, hunc, inquit, frondoso vertice collem, '
    line2 = 'Quis deus incertum est, habitat deus, '
    if not old.startswith(first + line1 + line2):
        raise ValueError('Unexpected Vergil note in 41.2')
    rest = old[len(first + line1 + line2):]
    note.text = None
    cit = ET.SubElement(note, T + 'cit')
    ET.SubElement(cit, T + 'bibl').text = first.rstrip()
    quote = ET.SubElement(cit, T + 'quote')
    ET.SubElement(quote, T + 'l').text = line1.rstrip()
    ET.SubElement(quote, T + 'l').text = line2.rstrip()
    ET.SubElement(note, T + 'p').text = ' ' + rest


def apply(root):
    """Apply verified verse overrides; return count of converted quotes."""
    count = 0
    for (letter, section, opening), breaks in VOLUME1.items():
        _to_quote(_find_p(root, letter, section, opening), breaks)
        count += 1
    for letter, section, opening in sorted(VOLUME3):
        _to_quote(_find_p(root, letter, section, opening))
        count += 1
    _split_108_9(root)
    _split_122_2(root)
    _quote_104_31(root)
    _continue_120_20(root)
    _split_115_14(root)
    _split_106_8(root)
    _split_86_13(root)
    _lineate_41_2_note(root)
    count += 7
    return count
