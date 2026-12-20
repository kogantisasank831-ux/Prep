"""Uploaded documents: layout, reading order, page routing, VLM reconciliation, chunks.

Every page arrives as the output of a layout-aware OCR pass: blocks with a
kind, a bounding box on a 0-1000 grid, OCR text and an OCR confidence. Some
blocks also carry ``vlm_text``: what a vision-language model reads when the
page image is sent to it. The VLM is simulated so the lab is deterministic;
its fixture text includes one deliberate misreading so reconciliation has
something to catch.

Tollgate Housing Co-operative, Larkspur Energy, Hollin Heating and every
person and number here are fictional.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Literal

BlockKind = Literal["text", "kv", "table", "figure"]
Source = Literal["ocr", "vlm"]


@dataclass(frozen=True)
class Block:
    kind: BlockKind
    bbox: tuple[int, int, int, int]  # x0, y0, x1, y1 on a 0-1000 grid
    text: str
    confidence: float = 0.97
    heading: bool = False
    vlm_text: str | None = None

    @property
    def width(self) -> int:
        return self.bbox[2] - self.bbox[0]


@dataclass(frozen=True)
class Page:
    number: int
    blocks: tuple[Block, ...]
    width_px: int = 1240  # A4 scanned at 150 dpi
    height_px: int = 1754

    @property
    def mean_confidence(self) -> float:
        scored = [b.confidence for b in self.blocks if b.kind != "figure"]
        return sum(scored) / len(scored) if scored else 0.0


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    owner: str
    pages: tuple[Page, ...]


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    title: str
    page: int
    kind: BlockKind
    text: str
    source: Source

    @property
    def cite(self) -> str:
        return f"[{self.title}, page {self.page}]"


@dataclass(frozen=True)
class IngestOptions:
    layout_order: bool = True
    use_vlm: bool = True
    reconcile: bool = True
    vlm_confidence_floor: float = 0.8


@dataclass
class IngestReport:
    chunks: list[Chunk] = field(default_factory=list)
    vlm_pages: list[tuple[str, int, tuple[str, ...]]] = field(default_factory=list)
    conflicts: list[tuple[str, int, str, str]] = field(default_factory=list)
    image_tokens: int = 0


TENANT = "tenant-4b"

CORPUS: tuple[Document, ...] = (
    Document(
        "tenancy",
        "Tenancy agreement",
        TENANT,
        (
            Page(
                1,
                (
                    Block(
                        "text",
                        (80, 40, 920, 80),
                        "Tollgate Housing Co-operative: assured shorthold tenancy",
                        heading=True,
                    ),
                    Block("kv", (80, 100, 480, 130), "Tenant: Dana Whitlow"),
                    Block(
                        "kv",
                        (520, 100, 920, 130),
                        "Property: Flat 4B, 27 Ashcombe Road",
                    ),
                    Block("kv", (80, 140, 480, 170), "Start date: 1 April 2026"),
                    Block("kv", (520, 140, 920, 170), "Fixed term: 12 months"),
                    Block(
                        "text",
                        (80, 220, 480, 250),
                        "Rent. The monthly rent is £1,240,",
                        heading=True,
                    ),
                    Block(
                        "text",
                        (520, 220, 920, 250),
                        "Pets. Small caged pets are allowed;",
                        heading=True,
                    ),
                    Block(
                        "text",
                        (80, 255, 480, 285),
                        "payable on the first day of each month by standing order.",
                    ),
                    Block(
                        "text",
                        (520, 255, 920, 285),
                        "cats and dogs need written permission from the co-operative.",
                    ),
                    Block(
                        "text",
                        (80, 320, 480, 350),
                        "Deposit. A deposit of £1,430 is protected",
                        heading=True,
                    ),
                    Block(
                        "text",
                        (520, 320, 920, 350),
                        "Bins. General waste is collected on Tuesdays",
                        heading=True,
                    ),
                    Block(
                        "text",
                        (80, 355, 480, 385),
                        "and returned within 10 days of the agreed end of the tenancy.",
                    ),
                    Block(
                        "text",
                        (520, 355, 920, 385),
                        "and recycling on alternate Fridays.",
                    ),
                ),
            ),
            Page(
                2,
                (
                    Block(
                        "text",
                        (80, 60, 920, 120),
                        "Repairs. Report repairs in the tenant portal or call 0300 555 0142. Emergency repairs, such as no heating or a gas smell, are attended within 24 hours. Routine repairs are completed within 20 working days.",
                        heading=True,
                    ),
                    Block(
                        "text",
                        (80, 140, 920, 190),
                        "Notice. After the fixed term either side may end the tenancy with two months of written notice.",
                        heading=True,
                    ),
                ),
            ),
        ),
    ),
    Document(
        "bill",
        "Energy and water bill",
        TENANT,
        (
            Page(
                1,
                (
                    Block(
                        "text",
                        (80, 40, 920, 80),
                        "Larkspur Energy: your bill",
                        heading=True,
                    ),
                    Block("kv", (80, 100, 480, 130), "Account number: 77120458"),
                    Block("kv", (520, 100, 920, 130), "Bill date: 2 March 2027"),
                    Block(
                        "table",
                        (80, 160, 920, 320),
                        "Charge | Period | Amount | Due\n"
                        "Electricity | 1 January to 28 February | £96.40 | 14 March\n"
                        "Gas | 1 January to 28 February | £71.15 | 14 March\n"
                        "Water | 1 January to 28 February | £38.20 | 21 March",
                        confidence=0.96,
                        vlm_text="Charge | Period | Amount | Due\n"
                        "Electricity | 1 January to 28 February | £96.40 | 14 March\n"
                        "Gas | 1 January to 28 February | £71.15 | 14 March\n"
                        "Water | 1 January to 28 February | £36.20 | 21 March",
                    ),
                    Block("kv", (520, 330, 920, 360), "Total due: £205.75"),
                    Block(
                        "figure",
                        (80, 400, 480, 700),
                        "",
                        confidence=0.0,
                        vlm_text="Meter photo. Electricity meter number 4471 shows a reading of 1,532 kWh, photographed on 28 February.",
                    ),
                ),
            ),
        ),
    ),
    Document(
        "quote",
        "Boiler repair quote",
        TENANT,
        (
            Page(
                1,
                (
                    Block(
                        "text",
                        (80, 40, 920, 80),
                        "HoIlin Heat1ng: quotat1on",
                        confidence=0.58,
                        heading=True,
                        vlm_text="Hollin Heating: quotation",
                    ),
                    Block(
                        "text",
                        (80, 120, 920, 200),
                        "Boiler. Rep1ace comb1 boi1er and f1ue. Tota1 £2,1B0 inc VAT.",
                        confidence=0.52,
                        heading=True,
                        vlm_text="Boiler. Replace combi boiler and flue. Total quote £2,180 including VAT.",
                    ),
                    Block(
                        "text",
                        (80, 220, 920, 280),
                        "Pay. Tenant contr1bution: n0ne; the co-0perative pays.",
                        confidence=0.55,
                        heading=True,
                        vlm_text="Payment. Tenant contribution: none; the co-operative pays the boiler quote in full.",
                    ),
                    Block(
                        "text",
                        (80, 300, 920, 340),
                        "Valid. This quote is va1id for 30 days.",
                        confidence=0.6,
                        heading=True,
                        vlm_text="Validity. This quote is valid for 30 days.",
                    ),
                ),
            ),
        ),
    ),
    Document(
        "other-tenancy",
        "Tenancy agreement",
        "tenant-9a",
        (
            Page(
                1,
                (
                    Block(
                        "text",
                        (80, 220, 920, 260),
                        "Rent. The monthly rent is £980, payable on the fifteenth of each month.",
                        heading=True,
                    ),
                ),
            ),
        ),
    ),
)


def reading_order(blocks: tuple[Block, ...], layout: bool = True) -> list[Block]:
    """Order blocks for reading.

    ``layout=False`` is the naive top-to-bottom, left-to-right sort, which
    interleaves the two columns of a page. ``layout=True`` treats full-width
    blocks as band separators and reads each band's left column before its
    right column.
    """
    by_position = sorted(blocks, key=lambda b: (b.bbox[1], b.bbox[0]))
    if not layout:
        return by_position
    ordered: list[Block] = []
    band: list[Block] = []

    def flush() -> None:
        left = [b for b in band if b.bbox[2] <= 500]
        right = [b for b in band if b.bbox[2] > 500]
        ordered.extend(sorted(left, key=lambda b: b.bbox[1]))
        ordered.extend(sorted(right, key=lambda b: b.bbox[1]))
        band.clear()

    for block in by_position:
        if block.width > 600:
            flush()
            ordered.append(block)
        else:
            band.append(block)
    flush()
    return ordered


def route_page(page: Page, floor: float = 0.8) -> tuple[str, ...]:
    """Reasons to send this page image to a VLM; empty means OCR is enough."""
    reasons: list[str] = []
    if any(b.kind == "figure" for b in page.blocks):
        reasons.append("figure")
    if page.mean_confidence < floor:
        reasons.append("low_ocr_confidence")
    return tuple(reasons)


def image_tokens(
    width_px: int,
    height_px: int,
    tile_px: int = 512,
    tokens_per_tile: int = 256,
    base_tokens: int = 64,
    max_side_px: int = 2048,
) -> int:
    """Estimate input tokens for one image under a tiling scheme.

    Many VLMs cut a resized image into fixed tiles and spend a fixed number of
    tokens per tile plus a small base. The defaults are illustrative, not any
    provider's price list: read your provider's formula and plug it in.
    """
    if min(width_px, height_px, tile_px, tokens_per_tile) <= 0:
        raise ValueError("sizes must be positive")
    scale = min(1.0, max_side_px / max(width_px, height_px))
    width, height = width_px * scale, height_px * scale
    tiles = math.ceil(width / tile_px) * math.ceil(height / tile_px)
    return base_tokens + tiles * tokens_per_tile


_NUMBERS = re.compile(r"\d[\d,.]*\d|\d")


def reconcile(block: Block, floor: float = 0.9) -> tuple[str, str | None]:
    """Choose OCR or VLM text for a block on a VLM-routed page.

    VLMs read figures and bad scans far better than OCR, but they can also
    misread a clean digit. Where OCR was confident and the two disagree on a
    number, keep the OCR text and report the conflict.
    """
    vlm = block.vlm_text if block.vlm_text is not None else block.text
    if block.confidence >= floor and _NUMBERS.findall(vlm) != _NUMBERS.findall(
        block.text
    ):
        return block.text, vlm
    return vlm, None


def _paragraphs(blocks: list[Block]) -> list[str]:
    paragraphs: list[list[str]] = []
    for block in blocks:
        if block.heading or not paragraphs:
            paragraphs.append([block.text])
        else:
            paragraphs[-1].append(block.text)
    return [" ".join(p) for p in paragraphs]


def table_rows(text: str) -> list[str]:
    """Turn a pipe table into one self-describing sentence per row.

    A row such as ``Water | ... | £38.20 | 21 March`` means nothing once it is
    separated from its header, so every row carries its column names.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    header = [h.strip() for h in lines[0].split("|")]
    rows: list[str] = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.split("|")]
        described = "; ".join(
            f"{h.lower()} {c}" for h, c in zip(header[1:], cells[1:], strict=True)
        )
        rows.append(f"{cells[0]} {header[0].lower()}: {described}.")
    return rows


def ingest(
    document: Document, options: IngestOptions = IngestOptions()
) -> IngestReport:
    """Turn one uploaded document into retrievable chunks with provenance."""
    report = IngestReport()
    for page in document.pages:
        reasons = (
            route_page(page, options.vlm_confidence_floor) if options.use_vlm else ()
        )
        source: Source = "vlm" if reasons else "ocr"
        if reasons:
            report.vlm_pages.append((document.doc_id, page.number, reasons))
            report.image_tokens += image_tokens(page.width_px, page.height_px)
        resolved: list[Block] = []
        for block in page.blocks:
            text = block.text
            if reasons:
                if options.reconcile:
                    text, conflict = reconcile(block)
                    if conflict is not None:
                        report.conflicts.append(
                            (document.doc_id, page.number, block.text, conflict)
                        )
                else:
                    text = block.vlm_text if block.vlm_text is not None else block.text
            if text:
                resolved.append(
                    Block(block.kind, block.bbox, text, block.confidence, block.heading)
                )
        ordered = reading_order(tuple(resolved), options.layout_order)

        pieces: list[tuple[BlockKind, str]] = []
        for block in ordered:
            if block.kind == "table":
                pieces.extend(("table", row) for row in table_rows(block.text))
            elif block.kind != "text":
                pieces.append((block.kind, block.text))
        texts = [b for b in ordered if b.kind == "text"]
        pieces.extend(("text", paragraph) for paragraph in _paragraphs(texts))
        report.chunks.extend(
            Chunk(document.doc_id, document.title, page.number, kind, text, source)
            for kind, text in pieces
        )
    return report


def library(owner: str, options: IngestOptions = IngestOptions()) -> IngestReport:
    """Ingest only the documents this caller uploaded."""
    combined = IngestReport()
    for document in CORPUS:
        if document.owner != owner:
            continue
        report = ingest(document, options)
        combined.chunks.extend(report.chunks)
        combined.vlm_pages.extend(report.vlm_pages)
        combined.conflicts.extend(report.conflicts)
        combined.image_tokens += report.image_tokens
    return combined
