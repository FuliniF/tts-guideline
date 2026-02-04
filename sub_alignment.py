#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

# Optional deps
try:
    from opencc import OpenCC

    _cc = OpenCC("s2t")  # Simplified -> Traditional
except Exception:
    _cc = None

try:
    from rapidfuzz.fuzz import ratio as fuzz_ratio
except Exception:
    fuzz_ratio = None


@dataclass
class SrtBlock:
    idx: int
    start: str
    end: str
    text: str


# ---------------------------
# SRT parse / write
# ---------------------------
TIME_RE = re.compile(r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})")


def read_srt(path: str) -> List[SrtBlock]:
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read().strip()

    blocks = []
    parts = re.split(r"\n\s*\n", raw, flags=re.MULTILINE)
    for p in parts:
        lines = [ln.rstrip("\n") for ln in p.splitlines() if ln.strip() != ""]
        if len(lines) < 3:
            continue
        idx = int(lines[0])
        m = TIME_RE.match(lines[1].strip())
        if not m:
            continue
        start, end = m.group(1), m.group(2)
        text = "\n".join(lines[2:]).strip()
        blocks.append(SrtBlock(idx=idx, start=start, end=end, text=text))
    return blocks


def write_srt(path: str, blocks: List[SrtBlock]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for b in blocks:
            f.write(f"{b.idx}\n")
            f.write(f"{b.start} --> {b.end}\n")
            f.write(b.text.strip() + "\n\n")


# ---------------------------
# Normalization helpers
# ---------------------------
PUNCT_RE = re.compile(r"[，,。．\.！!？?\:：;；、（）\(\)「」『』“”\"'\-\—\s]+")


def to_traditional(s: str) -> str:
    if _cc:
        return _cc.convert(s)
    return s


def to_traditional_strict(s: str) -> str:
    if _cc is None:
        raise RuntimeError(
            "opencc is required to guarantee Traditional Chinese output. Please install opencc."
        )
    return _cc.convert(s)


def normalize_for_match(s: str) -> str:
    """
    Normalize for matching only:
    - s2t (if opencc available)
    - lowercase (for latin)
    - remove punctuation/spaces
    """
    s = to_traditional(s)
    s = s.lower()
    s = PUNCT_RE.sub("", s)
    return s


def apply_aliases(s: str, aliases: List[Tuple[str, str]]) -> str:
    """
    Replace known wrong/probable variants in STT text BEFORE matching.
    aliases: [(pattern, replacement)] in regex or plain text.
    """
    for pat, rep in aliases:
        s = re.sub(pat, rep, s)
    return s


# ---------------------------
# Matching core
# ---------------------------
def similarity(a: str, b: str) -> float:
    """
    Return 0..1 similarity
    """
    if fuzz_ratio:
        return fuzz_ratio(a, b) / 100.0
    # fallback: simple difflib
    import difflib

    return difflib.SequenceMatcher(None, a, b).ratio()


def find_best_span(
    transcript_raw: str,
    transcript_norm: str,
    query_raw: str,
    query_norm: str,
    search_start_norm_idx: int,
    window_norm_len: int = 300,
    span_norm_min: int = 12,
    span_norm_max: int = 220,
) -> Tuple[int, int, float]:
    """
    Slide over transcript_norm starting near search_start_norm_idx,
    find best matching span against query_norm.

    Returns: (best_start_norm, best_end_norm, best_score)
    """
    n = len(transcript_norm)
    qlen = len(query_norm)
    if qlen < span_norm_min:
        span_norm_min = max(3, qlen)

    start_min = max(0, search_start_norm_idx)
    start_max = min(n - span_norm_min, search_start_norm_idx + window_norm_len)

    best = (start_min, min(start_min + qlen, n), 0.0)

    for s in range(start_min, start_max + 1):
        # candidate span lengths around qlen
        for L in (qlen, int(qlen * 1.2), int(qlen * 0.8)):
            L = max(span_norm_min, min(span_norm_max, L))
            e = min(n, s + L)
            cand = transcript_norm[s:e]
            if not cand:
                continue
            sc = similarity(query_norm, cand)
            if sc > best[2]:
                best = (s, e, sc)

    return best


def norm_index_to_raw_span(
    transcript_raw: str, transcript_norm: str, s_norm: int, e_norm: int
) -> Tuple[int, int]:
    """
    Map normalized indices back to raw transcript span (approx).
    We do a greedy scan aligning normalized chars to raw chars.
    """
    # Build mapping from norm idx -> raw idx
    raw = to_traditional(transcript_raw).lower()
    mapping = [-1] * (len(transcript_norm) + 1)

    ni = 0
    for ri, ch in enumerate(raw):
        ch_norm = PUNCT_RE.sub("", ch)
        if ch_norm == "":
            continue
        if ni < len(transcript_norm) and transcript_norm[ni] == ch_norm:
            mapping[ni] = ri
            ni += 1
            if ni >= len(transcript_norm):
                break

    # fill unmapped with nearest previous
    last = 0
    for i in range(len(mapping)):
        if mapping[i] == -1:
            mapping[i] = last
        else:
            last = mapping[i]

    rs = mapping[min(s_norm, len(transcript_norm))]
    re_ = mapping[min(e_norm - 1, len(transcript_norm) - 1)] + 1
    rs = max(0, min(rs, len(transcript_raw)))
    re_ = max(rs, min(re_, len(transcript_raw)))
    return rs, re_


def clean_span_text(span: str) -> str:
    # tidy whitespace
    span = re.sub(r"\s+", " ", span).strip()
    return span


def normalize_generated_subtitle_text(s: str) -> str:
    # Generated subtitles may be simplified; normalize to traditional first.
    return to_traditional_strict(s)


def align_srt_text_to_transcript(
    blocks: List[SrtBlock],
    transcript: str,
    aliases: Optional[List[Tuple[str, str]]] = None,
    min_accept_score: float = 0.55,
) -> List[SrtBlock]:
    """
    For each subtitle block:
    - normalize its text (and apply aliases)
    - find best matching span in transcript (normalized)
    - replace block text with the RAW transcript span (keeps punctuation, correct names)
    Also enforces monotonic progress through transcript (won't go backwards).
    """
    aliases = aliases or []

    transcript_raw = transcript.strip()
    transcript_norm = normalize_for_match(transcript_raw)

    cursor_norm = 0
    out = []

    for b in blocks:
        stt_raw = normalize_generated_subtitle_text(b.text.strip())
        stt_raw = apply_aliases(stt_raw, aliases)
        stt_norm = normalize_for_match(stt_raw)

        # Find best span near cursor
        s_norm, e_norm, score = find_best_span(
            transcript_raw=transcript_raw,
            transcript_norm=transcript_norm,
            query_raw=stt_raw,
            query_norm=stt_norm,
            search_start_norm_idx=cursor_norm,
        )

        if score < min_accept_score:
            # If too low, keep generated subtitle text (after s2t conversion).
            out.append(SrtBlock(b.idx, b.start, b.end, to_traditional_strict(stt_raw)))
            cursor_norm = min(
                len(transcript_norm), cursor_norm + max(5, len(stt_norm) // 2)
            )
            continue

        rs, re_ = norm_index_to_raw_span(
            transcript_raw, transcript_norm, s_norm, e_norm
        )
        replaced = to_traditional_strict(clean_span_text(transcript_raw[rs:re_]))

        out.append(SrtBlock(b.idx, b.start, b.end, replaced))

        # move cursor forward to end of match (monotonic)
        cursor_norm = max(cursor_norm, e_norm)

    return out


# ---------------------------
# Main
# ---------------------------
def align(srt_in: str, transcript_in: str, srt_out: str) -> None:
    with open(transcript_in, "r", encoding="utf-8") as f:
        transcript = f.read()

    blocks = read_srt(srt_in)

    # 你可以在這裡加「專名校正」：把 STT 常錯的詞替換成你想比對的形式
    # 左邊是 regex pattern，右邊是 replacement（建議用繁體）
    aliases = [
        (r"昆智晨", "kun-chih chen"),
        (r"扬名交通大学", "陽明交通大學"),
        (r"揚名交通大學", "陽明交通大學"),
    ]

    aligned = align_srt_text_to_transcript(
        blocks=blocks,
        transcript=transcript,
        aliases=aliases,
        min_accept_score=0.55,
    )

    write_srt(srt_out, aligned)
    print(f"Done. Wrote: {srt_out}")


def main():
    srt_in_dir = "subtitle/marin"
    transcript_in_dir = "temp_wavs_txts"
    srt_out_dir = "subtitle/marin_aligned"

    import os

    os.makedirs(srt_out_dir, exist_ok=True)

    # walk through srt_in_dir
    for fn in os.listdir(srt_in_dir):
        if not fn.lower().endswith(".srt"):
            continue
        srt_in = os.path.join(srt_in_dir, fn)
        srt_out = os.path.join(srt_out_dir, fn)
        transcript_in = os.path.join(transcript_in_dir, fn[:-4] + ".txt")

        if not os.path.isfile(transcript_in):
            print(f"Warning: transcript not found for {fn}, skipping.")
            continue

        align(srt_in, transcript_in, srt_out)


if __name__ == "__main__":
    main()
