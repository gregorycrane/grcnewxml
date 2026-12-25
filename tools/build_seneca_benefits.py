#!/usr/bin/env python3
"""Install Aubrey Stewart's De Beneficiis volume and CTS derivative."""

from copy import deepcopy
from pathlib import Path
import shutil

from lxml import etree


REPO = Path(__file__).resolve().parents[1]
SOURCE = Path(
    "/Users/gcrane/scratch/jupn/seneca_on_benefits_deepseek_qwen4_tei/"
    "outputs/seneca-benefits-aubrey-1912-sectioned-reviewed.xml"
)
REVIEW_ROOT = Path(
    "/Users/gcrane/scratch/jupn/seneca_on_benefits_deepseek_qwen4_tei"
)
VOLUME = REPO / "sources/volumes/aubrey/aubrey.seneca-on-benefits.1912.xml"
WORK_DIR = REPO / "data/phi1017/phi013"
WORK = WORK_DIR / "phi1017.phi013.aubrey1887-eng1.xml"
CTS = WORK_DIR / "__cts__.xml"
REVIEW = REPO / "sources/volumes/aubrey/review/benefits"

TEI = "http://www.tei-c.org/ns/1.0"
NS = {"tei": TEI}
XML = "http://www.w3.org/XML/1998/namespace"
URN = "urn:cts:latinLit:phi1017.phi013.aubrey1887-eng1"
PDF_NAME = "seneca-benefits-2015.93747.Annaeus-Seneca-On-Benefits.pdf"


def q(name):
    return f"{{{TEI}}}{name}"


def parse_fragment(value):
    return etree.fromstring(value.encode("utf-8"))


def xml_model_pi():
    return etree.ProcessingInstruction(
        "xml-model",
        'href="https://epidoc.stoa.org/schema/latest/tei-epidoc.rng" '
        'schematypens="http://relaxng.org/ns/structure/1.0"',
    )


def method_description(first_paragraph):
    project = etree.Element(q("projectDesc"))
    for text in (
        first_paragraph,
        "This electronic text was produced from page images of the 1912 reprint of "
        "Aubrey Stewart's translation. Two language models, DeepSeek and Qwen 4, "
        "independently transcribed and structured the text. This procedure was modeled "
        "on double-keyboarding: the two outputs were compared automatically, and places "
        "where they differed were reviewed and corrected. The review included chapter "
        "and book divisions, paragraph boundaries, footnote markers and texts, "
        "quotations, verse lines, headings, and other structural features. Differences "
        "limited to insignificant punctuation or quotation-mark style were ignored.",
        "Canonical section divisions were added in a separate stage. The reviewed English "
        "text was aligned independently by DeepSeek and Qwen 4 against the corresponding "
        "Latin text in canonical-latinLit. The two proposed alignments were compared, and "
        "passages for which the models proposed different section boundaries were reviewed "
        "and corrected. Section boundaries were determined by correspondence of meaning "
        "rather than by proportional word counts. The resulting English divisions reproduce "
        "the book, chapter, and section citation structure of the canonical Latin edition "
        "while preserving the wording and sequence of the English translation. Seven "
        "adjudicated boundaries remain marked as low-confidence pending renewed examination "
        "of the Latin section divisions.",
    ):
        p = etree.SubElement(project, q("p"))
        p.text = text
    return project


def base_header(title, uniform=None, cts_urn=None):
    header = etree.Element(q("teiHeader"))
    file_desc = etree.SubElement(header, q("fileDesc"))
    title_stmt = etree.SubElement(file_desc, q("titleStmt"))
    if uniform:
        node = etree.SubElement(title_stmt, q("title"), type="uniform")
        node.text = uniform
    node = etree.SubElement(title_stmt, q("title"), type="main")
    node.text = title
    author = etree.SubElement(title_stmt, q("author"))
    author.text = "Lucius Annaeus Seneca"
    for xml_id, responsibility, name in (
        ("aubrey", "Translation", "Aubrey Stewart"),
        ("deepseek", "Page extraction and section alignment", "DeepSeek"),
        ("qwen", "Page extraction, independent comparison, and section alignment", "Qwen 4"),
        ("manual", "Human review, correction, and alignment adjudication", "Gregory Crane"),
    ):
        stmt = etree.SubElement(title_stmt, q("respStmt"))
        stmt.set(f"{{{XML}}}id", xml_id)
        resp = etree.SubElement(stmt, q("resp"))
        resp.text = responsibility
        person = etree.SubElement(stmt, q("name"))
        person.text = name

    edition_stmt = etree.SubElement(file_desc, q("editionStmt"))
    edition = etree.SubElement(edition_stmt, q("edition"), n="aubrey1887-eng1")
    edition.text = "Reviewed model-assisted TEI transcription of the 1912 reprint"

    publication = etree.SubElement(file_desc, q("publicationStmt"))
    publisher = etree.SubElement(publication, q("publisher"))
    publisher.text = "Open Greek and Latin"
    date = etree.SubElement(publication, q("date"), when="2026-12-25")
    date.text = "2026-12-25"
    availability = etree.SubElement(publication, q("availability"))
    p = etree.SubElement(availability, q("p"))
    p.text = "The 1887 translation and its 1912 reprint are in the public domain."
    if cts_urn:
        ident = etree.SubElement(publication, q("idno"), type="CTS-URN")
        ident.text = cts_urn

    source_desc = etree.SubElement(file_desc, q("sourceDesc"))
    bibl = etree.SubElement(source_desc, q("biblStruct"))
    monogr = etree.SubElement(bibl, q("monogr"))
    author = etree.SubElement(monogr, q("author"))
    author.text = "Lucius Annaeus Seneca"
    title_node = etree.SubElement(monogr, q("title"), level="m")
    title_node.text = "L. Annaeus Seneca: On Benefits, addressed to Aebutius Liberalis"
    stmt = etree.SubElement(monogr, q("respStmt"))
    resp = etree.SubElement(stmt, q("resp"))
    resp.text = "Translated by"
    name = etree.SubElement(stmt, q("name"))
    name.text = "Aubrey Stewart"
    imprint = etree.SubElement(monogr, q("imprint"))
    place = etree.SubElement(imprint, q("pubPlace"))
    place.text = "London"
    publisher = etree.SubElement(imprint, q("publisher"))
    publisher.text = "G. Bell and Sons, Ltd."
    date = etree.SubElement(imprint, q("date"), when="1912")
    date.text = "1912"
    note = etree.SubElement(bibl, q("note"), type="translation-history")
    note.text = (
        "Stewart's translation was first published in 1887. The supplied witness is the "
        "1912 Bell reprint. Stewart states that he followed Gertz's 1876 Berlin edition "
        "of the Latin for De Beneficiis."
    )
    source_note = etree.SubElement(bibl, q("note"), type="source-file")
    source_note.text = f"Supplied scan: {PDF_NAME}"
    return header


def add_encoding(header, whole_volume):
    encoding = etree.SubElement(header, q("encodingDesc"))
    opening = (
        "This whole-volume source preserves the 1912 title matter, Stewart's preface, "
        "contents, all seven books, printed page boundaries, and notes. The CTS text under "
        "data/ is a derived publication, not a replacement for the volume source."
        if whole_volume
        else "The English book, chapter, and section divisions mirror the citation hierarchy "
        "of the corresponding canonical Latin edition. Page boundaries and the translator's "
        "notes are retained from the complete 1912 volume."
    )
    encoding.append(method_description(opening))
    editorial = etree.SubElement(encoding, q("editorialDecl"))
    p = etree.SubElement(editorial, q("p"))
    p.text = (
        "The text underwent two distinct rounds of model-assisted double-keyboarding: first "
        "for transcription and document structure, and subsequently for alignment with the "
        "canonical Latin section divisions. Human review concentrated on disagreements "
        "between the independently generated versions and incorporated recorded manual "
        "corrections. Section divs marked cert='low' and "
        "ana='#needs-latin-boundary-review' require renewed comparison with the Latin."
    )
    if not whole_volume:
        refs = parse_fragment(
            f'''<refsDecl xmlns="{TEI}" n="CTS">
              <cRefPattern n="section" matchPattern="(\\w+)\\.(\\w+)\\.(\\w+)" replacementPattern="#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1']/tei:div[@n='$2']/tei:div[@n='$3'])"><p>This pointer pattern extracts book, chapter, and section.</p></cRefPattern>
              <cRefPattern n="chapter" matchPattern="(\\w+)\\.(\\w+)" replacementPattern="#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1']/tei:div[@n='$2'])"><p>This pointer pattern extracts book and chapter.</p></cRefPattern>
              <cRefPattern n="book" matchPattern="(\\w+)" replacementPattern="#xpath(/tei:TEI/tei:text/tei:body/tei:div/tei:div[@n='$1'])"><p>This pointer pattern extracts book.</p></cRefPattern>
            </refsDecl>'''
        )
        encoding.append(refs)
        refs2 = parse_fragment(
            f'''<refsDecl xmlns="{TEI}" xml:id="CTS">
              <citeStructure match="/TEI/text/body" use="@xml:base">
                <citeStructure unit="book" delim=":" match="div/div[@subtype='book']" use="@n">
                  <citeStructure unit="chapter" delim="." match="div[@subtype='chapter']" use="@n">
                    <citeStructure unit="section" delim="." match="div[@subtype='section']" use="@n"/>
                  </citeStructure>
                </citeStructure>
              </citeStructure>
            </refsDecl>'''
        )
        encoding.append(refs2)

    profile = etree.SubElement(header, q("profileDesc"))
    usage = etree.SubElement(profile, q("langUsage"))
    language = etree.SubElement(usage, q("language"), ident="eng")
    language.text = "English"
    revision = etree.SubElement(header, q("revisionDesc"))
    change = etree.SubElement(revision, q("change"), when="2026-12-25", who="#manual")
    change.text = (
        "Created reviewed TEI, applied human model-selection decisions, aligned section "
        "boundaries to the canonical Latin text, and retained seven low-confidence boundary "
        "flags for later Latin review."
    )


def front_matter():
    front = parse_fragment(
        f'''<front xmlns="{TEI}">
          <div type="textpart" subtype="title-page">
            <pb n="half-title" facs="{PDF_NAME}#page=2"/>
            <head>Bohn's Classical Library</head><p>Seneca on Benefits</p>
          </div>
          <div type="textpart" subtype="publisher-list">
            <pb n="publisher-list" facs="{PDF_NAME}#page=3"/>
            <p>London: G. Bell &amp; Sons, Limited, Portugal Street, Kingsway, W.C.; Cambridge: Deighton, Bell &amp; Co.; New York: The Macmillan Co.; Bombay: A. H. Wheeler &amp; Co.</p>
          </div>
          <div type="textpart" subtype="title-page">
            <pb n="title-page" facs="{PDF_NAME}#page=4"/>
            <head>L. Annaeus Seneca: On Benefits</head>
            <p rend="subtitle">Addressed to Aebutius Liberalis</p>
            <p rend="byline">Translated by Aubrey Stewart, M.A., late Fellow of Trinity College, Cambridge</p>
            <p rend="imprint">London: G. Bell and Sons, Ltd., 1912</p>
          </div>
          <div type="textpart" subtype="printer">
            <pb n="title-verso" facs="{PDF_NAME}#page=5"/>
            <p rend="printer">Chiswick Press: Charles Whittingham and Co., Tooks Court, Chancery Lane, London.</p>
          </div>
          <div type="textpart" subtype="preface">
            <pb n="v" facs="{PDF_NAME}#page=6"/><head>Preface</head>
            <p>Seneca, the favourite classic of the early fathers of the church and of the Middle Ages, whom Jerome, Tertullian, and Augustine speak of as “Seneca noster,” who was believed to have corresponded with St. Paul, and upon whom Calvin wrote a commentary,<ref type="footnote" n="1" target="#fn-preface-v-1">1</ref> seems almost forgotten in modern times. Perhaps some of his popularity may have been due to his being supposed to be the author of those tragedies which the world has long ceased to read, but which delighted a period that preferred Euripides to Aeschylus: while casuists must have found congenial matter in an author whose fantastic cases of conscience are often worthy of Sanchez or Escobar. Yet Seneca's morality is always pure, and from him we gain, albeit at second hand, an insight into the doctrines of the Greek philosophers, Zeno, Epicurus, Chrysippus, &amp;c., whose precepts and system of religious thought had in cultivated Roman society taken the place of the old worship of Jupiter and Quirinus.</p>
            <note type="footnote" place="bottom" n="1" xml:id="fn-preface-v-1">On the “De Clementia,” an odd subject for the man who burned Servetus alive for differing with him.</note>
            <p>Since Lodge's edition (fol. 1614), no complete translation of Seneca has been published in England, though Sir Roger L'Estrange wrote paraphrases of several Dialogues, which seem to have been enormously popular, running through more than sixteen editions. I think we may conjecture that Shakespeare had seen Lodge's translation,<pb n="vi" facs="{PDF_NAME}#page=7"/> from several allusions to philosophy, to that impossible conception “the wise man,” and especially from a passage in “All's Well that ends Well,” which seems to breathe the very spirit of “De Beneficiis.”</p>
            <quote><lg><l>“'Tis pity—</l><l>That wishing well had not a body in it</l><l>Which might be felt: that we, the poorer born,</l><l>Whose baser stars do shut us up in wishes,</l><l>Might with effects of them follow our friends</l><l>And show what we alone must think; which never</l><l>Returns us thanks.”</l></lg><bibl>All's Well that ends Well, Act i. sc. 1</bibl></quote>
            <p>Though, if this will not fit the supposed date of that play, he may have taken the idea from “The Woorke of Lucius Annæus Seneca concerning Benefyting, that is too say, the dooing, receyving, and requyting of good turnes, translated ot of Latin by A. Golding. J. Day, London, 1578.” And even during the Restoration, Pepys's ideal of virtuous and lettered seclusion is a country house in whose garden he might sit on summer afternoons with his friend, Sir W. Coventry, “it maybe, to read a chapter of Seneca.” In sharp contrast to this is Vahlen's preface to the minor Dialogues, which he edited after the death of his friend Koch, who had begun that work, in which he remarks that “he has read much of this writer, in order to perfect his knowledge of Latin, for otherwise he neither admires his artificial subtleties of thought, nor his childish mannerisms of style” (Vahlen, preface, p. v., ed. 1879, Jena).</p>
            <p>Yet by the student of the history of Rome under the Caesars, Seneca is not to be neglected, because, whatever may be thought of the intrinsic merit of his speculations, he represents, more perhaps even than Tacitus, the intellectual characteristics of his age, and the tone of society in Rome—nor could we well spare the gossiping stories which we find imbedded in his graver dissertations. The follow-<pb n="vii" facs="{PDF_NAME}#page=8"/>ing extract from Dean Merivale's “History of the Romans under the Empire” will show the estimate of him which has been formed by that accomplished writer:—</p>
            <quote>
              <p>“At Rome, we have no reason to suppose that Christianity was only the refuge of the afflicted and miserable; rather, if we may lay any stress on the documents above referred to, it was first embraced by persons in a certain grade of comfort and respectability; by persons approaching to what we should call the middle classes in their condition, their education, and their moral views. Of this class Seneca himself was the idol, the oracle; he was, so to speak, the favourite preacher of the more intelligent and humane disciples of nature and virtue. Now the writings of Seneca show, in their way, a real anxiety among this class to raise the moral tone of mankind around them; a spirit of reform, a zeal for the conversion of souls, which, though it never rose, indeed, under the teaching of the philosophers, to boiling heat, still simmered with genial warmth on the surface of society. Far different as was their social standing-point, far different as were the foundations and the presumed sanctions of their teaching respectively, Seneca and St. Paul were both moral reformers; both, be it said with reverence, were fellow-workers in the cause of humanity, though the Christian could look beyond the proximate aims of morality and prepare men for a final development on which the Stoic could not venture to gaze. Hence there is so much in their principles, so much even in their language, which agrees together, so that the one has been thought, though it must be allowed without adequate reason, to have borrowed directly from the other.<ref type="footnote" n="1" target="#fn-preface-vii-1">1</ref> But the philosopher<pb n="viii" facs="{PDF_NAME}#page=9"/> be it remembered, discoursed to a large and not inattentive audience, and surely the soil was not all unfruitful on which his seed was scattered when he proclaimed that <hi rend="italic">God dwells not in temples of wood and stone, nor wants the ministrations of human hands</hi>:<ref type="footnote" n="1" target="#fn-preface-viii-1">1</ref> <hi rend="italic">that He has no delight in the blood of victims</hi>:<ref type="footnote" n="2" target="#fn-preface-viii-2">2</ref> <hi rend="italic">that He is near to all His creatures</hi>:<ref type="footnote" n="3" target="#fn-preface-viii-3">3</ref> <hi rend="italic">that His Spirit resides in men's hearts</hi>:<ref type="footnote" n="4" target="#fn-preface-viii-4">4</ref> <hi rend="italic">that all men are truly His offspring</hi>:<ref type="footnote" n="5" target="#fn-preface-viii-5">5</ref> <hi rend="italic">that we are members of one body, which is God or Nature</hi>:<ref type="footnote" n="6" target="#fn-preface-viii-6">6</ref> <hi rend="italic">that men must believe in God before they can approach Him</hi>:<ref type="footnote" n="7" target="#fn-preface-viii-7">7</ref> <hi rend="italic">that the true service of God is to be like unto Him</hi>:<ref type="footnote" n="8" target="#fn-preface-viii-8">8</ref> <hi rend="italic">that all men have sinned, and none performed all the works of the law</hi>:<ref type="footnote" n="9" target="#fn-preface-viii-9">9</ref> <hi rend="italic">that God is no respecter of nations, ranks, or conditions, but all, barbarian and Roman, bond and free, are alike under His all-seeing Providence</hi>.<ref type="footnote" n="10" target="#fn-preface-viii-10">10</ref></p>
              <p>“St. Paul enjoined submission and obedience even to the tyranny of Nero, and Seneca fosters no ideas subversive of political subjection. Endurance is the paramount virtue of the Stoic. To forms of government the wise man was<pb n="ix" facs="{PDF_NAME}#page=10"/> wholly indifferent; they were among the external circumstances above which his spirit soared in serene self-contemplation. We trace in Seneca no yearning for a restoration of political freedom, nor does he even point to the senate, after the manner of the patriots of the day, as a legitimate check to the autocracy of the despot. The only mode, in his view, of tempering tyranny is to educate the tyrant himself in virtue. His was the self-denial of the Christians, but without their anticipated compensation. It seems impossible to doubt that in his highest flights of rhetoric—and no man ever recommended the unattainable with a finer grace—Seneca must have felt that he was labouring to build up a house without foundations; that his system, as Caius said of his style, was sand without lime. He was surely not unconscious of the inconsistency of his own position, as a public man and a minister, with the theories to which he had wedded himself; and of the impossibility of preserving in it the purity of his character as a philosopher or a man. He was aware that in the existing state of society at Rome, wealth was necessary to men high in station; wealth alone could retain influence, and a poor minister became at once contemptible. The distributor of the Imperial favours must have his banquets, his receptions, his slaves and freedmen; he must possess the means of attracting if not of bribing; he must not seem too virtuous, too austere, among an evil generation; in order to do good at all he must swim with the stream, however polluted it might be. All this inconsistency Seneca must have contemplated without blenching; and there is something touching in the serenity he preserved amidst the conflict that must have perpetually raged between his natural sense and his acquired principles. Both Cicero and Seneca were men of many weaknesses, and we remark them the more because both were pretenders to unusual strength of character; but while Cicero lapsed<pb n="x" facs="{PDF_NAME}#page=11"/> into political errors, Seneca cannot be absolved of actual crime. Nevertheless, if we may compare the greatest masters of Roman wisdom together, the Stoic will appear, I think, the more earnest of the two, the more anxious to do his duty for its own sake, the more sensible of the claims of mankind upon him for such precepts of virtuous living as he had to give. In an age of unbelief and compromise he taught that Truth was positive and Virtue objective. He conceived, what never entered Cicero's mind, the idea of improving his fellow-creatures; he had, what Cicero had not, a heart for conversion to Christianity.”</p>
            </quote>
            <note type="footnote" place="bottom" n="1" xml:id="fn-preface-vii-1">It is hardly necessary to refer to the pretended letters between St. Paul and Seneca. Besides the evidence from style, some of the dates they contain are quite sufficient to condemn them as clumsy forgeries. They are mentioned, but with no expression of belief in their genuineness, by Jerome and Augustine. See Jones, “On the Canon,” ii. 80.</note>
            <note type="footnote" place="bottom" n="1" xml:id="fn-preface-viii-1">Sen., Ep. 95, and in Lactantius, Inst. vi.</note>
            <note type="footnote" place="bottom" n="2" xml:id="fn-preface-viii-2">Ep. 116: “Colitur Deus non tauris sed pia et recta voluntate.”</note>
            <note type="footnote" place="bottom" n="3" xml:id="fn-preface-viii-3">Ep. 41, 73.</note>
            <note type="footnote" place="bottom" n="4" xml:id="fn-preface-viii-4">Ep. 46: “Sacer intra nos spiritus sedet.”</note>
            <note type="footnote" place="bottom" n="5" xml:id="fn-preface-viii-5">“De Prov.,” i.</note>
            <note type="footnote" place="bottom" n="6" xml:id="fn-preface-viii-6">Ep. 93, 95: “Membra sumus magni corporis.”</note>
            <note type="footnote" place="bottom" n="7" xml:id="fn-preface-viii-7">Ep. 95: “Primus Deorum cultus est Deos credere.”</note>
            <note type="footnote" place="bottom" n="8" xml:id="fn-preface-viii-8">Ep. 95: “Satis coluit quisquis imitatus est.”</note>
            <note type="footnote" place="bottom" n="9" xml:id="fn-preface-viii-9">Sen. de Ira. i. 14; ii. 27: “Quis est iste qui se profitetur omnibus legibus innocentem?”</note>
            <note type="footnote" place="bottom" n="10" xml:id="fn-preface-viii-10">“De Benef.,” iii. 18: “Virtus omnes admittit, libertinos, servos, reges.” These and many other passages are collected by Champagny, ii. 546, after Fabricius and others, and compared with well-known texts of Scripture. The version of the Vulgate shows a great deal of verbal correspondence. M. Troplong remarks, after De Maistre, that Seneca has written a fine book on Providence, for which there was not even a name at Rome in the time of Cicero.—“L'Influence du Christianisme,” &amp;c., i., ch. 4.</note>
            <p>To this eloquent account of Seneca's position and of the tendency of his writings I have nothing to add. The main particulars of his life, his Spanish extraction (like that of Lucan and Martial), his father's treatises on Rhetoric, his mother Helvia, his brothers, his wealth, his exile in Corsica, his outrageous flattery of Claudius and his satiric poem on his death—“The Vision of Judgment,” Merivale calls it, after Lord Byron—his position as Nero's tutor, and his death, worthy at once of a Roman and a Stoic, by the orders of that tyrant, may be read of in “The History of the Romans under the Empire,” or in the article “Seneca” in the “Dictionary of Classical Biography,” and need not be reproduced here: but I cannot resist pointing out how entirely Grote's view of the “Sophists” as a sort of established clergy, and Seneca's account of the various sects of philosophers as representing the religious thought of the time, is illustrated by his anecdote of Julia Augusta, the mother of Tiberius, better known to English readers as Livia the wife of Augustus, who in her first agony of grief at the loss of her first husband applied to his Greek philosopher, Areus, as to a kind of domestic chaplain, for spiritual consolation. (“Ad Marciam de Consolatione,” ch. iv.)</p>
            <p>I take this opportunity of expressing my gratitude to the<pb n="xi" facs="{PDF_NAME}#page=12"/> Rev. J. E. B. Mayor, Professor of Latin in the University of Cambridge, for his kindness in finding time among his many and important literary labours for reading and correcting the proofs of this work.</p>
            <p>The text which I have followed for <title>De Beneficiis</title> is that of Gertz, Berlin (1876).</p>
            <p rend="signature">Aubrey Stewart.</p><dateline>London, March, 1887.</dateline>
          </div>
          <div type="textpart" subtype="contents">
            <pb n="xiii" facs="{PDF_NAME}#page=14"/><head>Contents</head>
            <list>
              <item>Book I. The prevalence of ingratitude—How a benefit ought to be bestowed—The three Graces—Benefits are the chief bond of human society—What we owe in return for a benefit received—A benefit consists not of a thing but of the wish to do good—Socrates and Aeschines—What kinds of benefits should be bestowed, and in what manner—Alexander and the franchise of Corinth <ref target="#page-1">1</ref></item>
              <item>Book II. Many men give through weakness of character—We ought to give before our friends ask—Many benefits are spoiled by the manner of the giver—Marius Nepos and Tiberius—Some benefits should be given secretly—We must not give what would harm the receiver—Alexander's gift of a city—Interchange of benefits like a game of ball—From whom ought one to receive a benefit?—Examples—How to receive a benefit—Ingratitude caused by self-love, by greed, or by jealousy—Gratitude and repayment not the same thing—Phidias and the statue <ref target="#page-21">21</ref></item>
              <item>Book III. Ingratitude—Is it worse to be ungrateful for kindness or not even to remember it?—Should ingratitude be punished by law?—Can a slave bestow a benefit?—Can a son bestow a benefit upon his father?—Examples <ref target="#page-53">53</ref></item>
              <item>Book IV. Whether the bestowal of benefits and the return of gratitude for them are desirable objects in themselves? Does God bestow benefits?—How to choose the man to be benefited—We ought not to look for any return—True gratitude—Of keeping one's promise—Philip and the soldier—Zeno <ref target="#page-86">86</ref></item>
              <item>Book V. Of being worsted in a contest of benefits—Socrates and Archelaus—Whether a man can be grateful to himself, or can bestow a benefit upon himself—Examples of ingratitude—Dialogue on ingratitude—Whether one should remind one's<pb n="xiv" facs="{PDF_NAME}#page=15"/> friends of what one has done for them—Caesar and the soldier—Tiberius <ref target="#page-123">123</ref></item>
              <item>Book VI. Whether a benefit can be taken from one by force—Benefits depend upon thought—We are not grateful for the advantages which we receive from inanimate Nature, or from dumb animals—In order to lay me under an obligation you must benefit me intentionally—Cleanthes's story of the two slaves—Of benefits given in a mercenary spirit—Physicians and teachers bestow enormous benefits, yet are sufficiently paid by a moderate fee—Plato and the ferryman—Are we under an obligation to the sun and moon?—Ought we to wish that evil may befall our benefactors, in order that we may show our gratitude by helping them? <ref target="#page-156">156</ref></item>
              <item>Book VII. The cynic Demetrius—his rules of conduct—Of the truly wise man—Whether one who has done everything in his power to return a benefit has returned it—Ought one to return a benefit to a bad man?—The Pythagorean and the shoemaker—How one ought to bear with the ungrateful <ref target="#page-196">196</ref></item>
            </list>
          </div>
        </front>'''
    )
    return front


def identify_pages(root):
    for pb in root.xpath(".//tei:pb", namespaces=NS):
        n = pb.get("n")
        if n and n.isdigit() and pb.get(f"{{{XML}}}id") is None:
            pb.set(f"{{{XML}}}id", f"page-{n}")


def make_volume(source_work):
    root = etree.Element(q("TEI"), nsmap={None: TEI})
    root.set(f"{{{XML}}}lang", "eng")
    header = base_header(
        "Seneca: On Benefits, translated by Aubrey Stewart (1912 reprint)"
    )
    add_encoding(header, whole_volume=True)
    root.append(header)
    text = etree.SubElement(root, q("text"))
    text.set(f"{{{XML}}}lang", "eng")
    text.append(front_matter())
    body = etree.SubElement(text, q("body"))
    edition = etree.SubElement(body, q("div"), type="edition", n="seneca-on-benefits-aubrey-1912")
    edition.append(deepcopy(source_work))
    identify_pages(root)
    return etree.ElementTree(root)


def make_work(source_work):
    root = etree.Element(q("TEI"), nsmap={None: TEI})
    root.set(f"{{{XML}}}lang", "eng")
    header = base_header(
        "On Benefits: Aubrey Stewart's English translation", "De Beneficiis", URN
    )
    add_encoding(header, whole_volume=False)
    root.append(header)
    text = etree.SubElement(root, q("text"))
    text.set(f"{{{XML}}}lang", "eng")
    body = etree.SubElement(text, q("body"), n=URN)
    body.set(f"{{{XML}}}lang", "eng")
    body.set(f"{{{XML}}}base", URN)
    translation = etree.SubElement(body, q("div"), n=URN, type="translation")
    translation.set(f"{{{XML}}}lang", "eng")
    head = etree.SubElement(translation, q("head"), type="work")
    head.text = "On Benefits"
    for child in source_work:
        if child.tag == q("head"):
            continue
        translation.append(deepcopy(child))
    identify_pages(root)
    return etree.ElementTree(root)


def write_tree(tree, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tree.getroot().addprevious(xml_model_pi())
    tree.write(str(path), encoding="UTF-8", xml_declaration=True, pretty_print=True)


def main():
    source = etree.parse(str(SOURCE))
    works = source.xpath(
        '//tei:div[@type="textpart"][@subtype="work"][@n="de-beneficiis"]',
        namespaces=NS,
    )
    if len(works) != 1:
        raise ValueError(f"Expected one De Beneficiis work, found {len(works)}")
    source_work = works[0]
    source_work.set("corresp", "urn:cts:latinLit:phi1017.phi013")
    source_work.set(f"{{{XML}}}base", URN)
    write_tree(make_volume(source_work), VOLUME)
    write_tree(make_work(source_work), WORK)

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    CTS.write_text(
        f'''<?xml version="1.0" encoding="UTF-8"?>\n'''
        f'''<ti:work xmlns:ti="http://chs.harvard.edu/xmlns/cts" urn="urn:cts:latinLit:phi1017.phi013" groupUrn="urn:cts:latinLit:phi1017" xml:lang="lat">\n'''
        f'''  <ti:title xml:lang="lat">De Beneficiis</ti:title>\n'''
        f'''  <ti:translation urn="{URN}" workUrn="urn:cts:latinLit:phi1017.phi013" xml:lang="eng">\n'''
        f'''    <ti:label xml:lang="eng">On Benefits</ti:label>\n'''
        f'''    <ti:description xml:lang="eng">Seneca, Lucius Annaeus. On Benefits. Aubrey Stewart, translator. London: G. Bell and Sons, 1887; 1912 reprint. Reviewed TEI transcription aligned by section to the canonical Latin edition.</ti:description>\n'''
        f'''  </ti:translation>\n'''
        f'''</ti:work>\n''',
        encoding="utf-8",
    )

    REVIEW.mkdir(parents=True, exist_ok=True)
    for relative in (
        "review/seneca-benefits-section-full-decisions.csv",
        "reports/section-full-disagreements.csv",
    ):
        source_path = REVIEW_ROOT / relative
        shutil.copy2(source_path, REVIEW / source_path.name)
    print(VOLUME)
    print(WORK)
    print(CTS)


if __name__ == "__main__":
    main()
