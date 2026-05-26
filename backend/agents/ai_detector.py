"""
AI-content detection engine — ported from detect.ts (Plagiarism Detector project).

Pure, deterministic Python — runs anywhere, no model required.

Signals detect structural and rhetorical fingerprints of LLM prose:
em-dash overuse, tricolon, antithesis, AI vocabulary, enumerated rhetoric,
perplexity, burstiness, signposting/hedging, copula avoidance, 3-gram
repetition, punchy one-liners, and lexical diversity. Human-voice cues
(first-person, contractions, informal markers) reduce the score.
"""
import math
import re
from typing import Any

# ---------------------------------------------------------------------------
# Phrase / word banks
# ---------------------------------------------------------------------------

AI_PHRASES = [
    "in today's fast-paced world",
    "in the realm of",
    "in the world of",
    "it is important to note",
    "it is worth noting",
    "it's important to note",
    "it's worth noting",
    "delve into",
    "delving into",
    "navigate the complexities",
    "navigating the complexities",
    "a testament to",
    "plays a crucial role",
    "plays a pivotal role",
    "plays a vital role",
    "plays a key role",
    "a crucial role",
    "a pivotal role",
    "a vital role",
    "a game changer",
    "game-changer",
    "in conclusion",
    "in summary",
    "to summarize",
    "the bottom line",
    "when it comes to",
    "at the end of the day",
    "the digital age",
    "ever-evolving",
    "ever-changing",
    "evolving landscape",
    "rich tapestry",
    "tapestry of",
    "unlock the potential",
    "unlock the power",
    "harness the power",
    "leverage the power",
    "it is essential to",
    "it is crucial to",
    "first and foremost",
    "needless to say",
    "in essence",
    "fast-paced",
    "cutting-edge",
    "state-of-the-art",
    "seamless integration",
    "robust solution",
    "holistic approach",
    "paradigm shift",
    "in the grand scheme of things",
    "embark on a journey",
    "embark on this journey",
    "shed light on",
    "pave the way",
    "stand the test of time",
    "let's dive in",
    "let's explore",
    "dive deeper",
    "look no further",
    "the key takeaway",
    "as we navigate",
    "underscores the importance",
    "underscore the importance",
    "highlights the importance",
    "highlight the importance",
    "deserves particular attention",
    "deserves attention",
    "should not be underestimated",
    "cannot be overstated",
    "fostering a sense of",
    "a wide range of",
    "a myriad of",
    "myriad of",
    "a plethora of",
    "plethora of",
    "elevate your",
    "take it to the next level",
    "sets the stage",
    "set the stage",
    "marks a shift",
    "represents a shift",
    "is no longer a",
    "is not just about",
    "more than just",
    "worth adopting",
]

AI_WORDS = [
    "delve",
    "delving",
    "underscore",
    "underscores",
    "underscoring",
    "testament",
    "tapestry",
    "realm",
    "landscape",
    "leverage",
    "leveraging",
    "harness",
    "harnessing",
    "seamless",
    "seamlessly",
    "robust",
    "pivotal",
    "crucial",
    "cutting-edge",
    "multifaceted",
    "nuanced",
    "holistic",
    "paradigm",
    "ecosystem",
    "imperative",
    "transformative",
    "intricate",
    "intricacies",
    "meticulous",
    "meticulously",
    "vibrant",
    "bolster",
    "bolstered",
    "foster",
    "fostering",
    "garner",
    "showcase",
    "showcases",
    "spearhead",
    "spearheaded",
    "unveil",
    "unveils",
    "uncover",
    "unlock",
    "profound",
    "interplay",
    "synergy",
    "burgeoning",
    "formidable",
    "indelible",
    "enduring",
    "compelling",
    "noteworthy",
    "evolving",
    "boasts",
    "myriad",
    "plethora",
    "navigate",
    "navigating",
    "streamline",
    "streamlined",
    "empower",
    "empowering",
]

TRANSITIONS = [
    "moreover",
    "furthermore",
    "additionally",
    "consequently",
    "therefore",
    "thus",
    "hence",
    "nevertheless",
    "nonetheless",
    "notably",
    "importantly",
    "ultimately",
    "subsequently",
    "accordingly",
    "indeed",
    "essentially",
    "fundamentally",
    "specifically",
    "particularly",
    "overall",
]

HEDGES = [
    "may",
    "might",
    "could",
    "generally",
    "typically",
    "often",
    "usually",
    "potentially",
    "arguably",
    "relatively",
    "somewhat",
    "various",
    "several",
    "numerous",
]

_CONTRACTIONS_RE = re.compile(
    r"\b(?:i'm|you're|we're|they're|it's|that's|can't|won't|don't|doesn't|"
    r"didn't|isn't|aren't|wasn't|weren't|i'll|you'll|we'll|i've|you've|we've|"
    r"i'd|you'd|he's|she's|let's|there's|here's|what's|who's)\b",
    re.IGNORECASE,
)

_COPULA_AVOID_RE = re.compile(
    r"\b(?:serves? as|stands? as|marks? (?:a|an|the)|represents? (?:a|an|the)|"
    r"embodies|exemplifies|constitutes|frames? \w+ as|positions? \w+ as|functions? as)\b",
    re.IGNORECASE,
)

_INFORMAL_RE = re.compile(
    r"\b(?:honestly|frankly|anyway|anyhow|basically|literally|kinda|sorta|"
    r"kind of|sort of|i guess|i mean|you know|to be honest|tbh|gonna|wanna|"
    r"gotta|yeah|nope|okay|ok|stuff|things like that|or whatever|a bit|"
    r"a little|pretty much|like really)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text)
    matches = re.findall(r"[^.!?]+[.!?]*", text)
    return [s.strip() for s in matches if s.strip()]


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def _clamp01(n: float) -> float:
    return max(0.0, min(1.0, n))


def _tone_for(score: float) -> str:
    if score < 0.34:
        return "good"
    if score < 0.67:
        return "warn"
    return "bad"


def _per_k(count: int, word_count: int) -> float:
    return (count / word_count) * 1000 if word_count > 0 else 0.0


def _count_regex(text: str, pattern: re.Pattern) -> int:
    return len(pattern.findall(text))


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

def _dash_signal(text: str, wc: int) -> dict:
    dashes = len(re.findall(r"\s*(?:—|–|--| - )\s*", text))
    smart_quotes = len(re.findall("[‘’“”]", text))
    per_1k = _per_k(dashes, wc)
    dash_score = _clamp01((per_1k - 1) / 6)
    quote_score = 0.2 if (smart_quotes > 0 and wc > 80) else 0.0
    score = _clamp01(dash_score + quote_score)
    detail = (
        f"{dashes} em/en-dashes ({per_1k:.1f} per 1k words)"
        + (f", {smart_quotes} smart quotes. " if smart_quotes > 0 else ". ")
        + (
            "Heavy em-dash habit — a hallmark of LLM output."
            if dash_score > 0.6
            else "Noticeable dash usage."
            if dash_score > 0.3
            else "Dash usage within human norms."
        )
    )
    return {"key": "dashes", "label": "Em-dash / typography", "score": score,
            "weight": 0.16, "detail": detail, "tone": _tone_for(score)}


def _tricolon_signal(text: str, wc: int) -> dict:
    conj_series = re.findall(r"(?:[^,;:.!?()\n]+,\s+){2,}(?:and|or|but)\s+[^,;:.!?()\n]+", text, re.IGNORECASE)
    asyndetic = re.findall(
        r"[A-Za-z][\w'-]*(?:\s+[\w'-]+){1,3},\s+[A-Za-z][\w'-]*(?:\s+[\w'-]+){1,3},\s+[A-Za-z][\w'-]*(?:\s+[\w'-]+){1,3}(?=[.;:!?]|$)",
        text,
    )
    total = len(conj_series) + len(asyndetic)
    per_1k = _per_k(total, wc)
    score = _clamp01((per_1k - 0.8) / 5)
    detail = (
        f"{total} three-part / list series ({per_1k:.1f} per 1k words). "
        + (
            "Obsessive triadic structure — a strong AI tell."
            if score > 0.6
            else "Several triadic lists."
            if score > 0.3
            else "Normal use of lists."
        )
    )
    return {"key": "tricolon", "label": "Rule of three (tricolon)", "score": score,
            "weight": 0.15, "detail": detail, "tone": _tone_for(score)}


def _antithesis_signal(text: str, wc: int) -> dict:
    patterns = [
        (re.compile(r"\bnot just\b[^.?!]{1,70}?\b(?:but|it'?s|but also)\b", re.IGNORECASE), "'not just X but Y'"),
        (re.compile(r"\bnot only\b[^.?!]{1,70}?\bbut\b", re.IGNORECASE), "'not only X but Y'"),
        (re.compile(r"\b(?:isn'?t|aren'?t|wasn'?t|is not|are not)\b[^.?!]{0,55}?[,.;—–-]\s*(?:it'?s|they'?re|it is|but)\b", re.IGNORECASE), "'isn't X — it's Y'"),
        (re.compile(r"\b(?:it'?s|this is|that'?s)\s+not\b[^.?!]{1,55}?[,;.]\s*(?:it'?s|it is|but)\b", re.IGNORECASE), "'it's not X, it's Y'"),
        (re.compile(r"\bno longer\b[^.?!]{1,60}?\bbut\b", re.IGNORECASE), "'no longer X but Y'"),
        (re.compile(r"\bless (?:of )?(?:a|an)\b[^.?!]{1,50}?\bthan\b", re.IGNORECASE), "'less of a X than Y'"),
        (re.compile(r"\bnot\b[^.?!]{1,12}?\bbut rather\b", re.IGNORECASE), "'not X but rather Y'"),
    ]
    total = sum(len(p.findall(text)) for p, _ in patterns)
    per_1k = _per_k(total, wc)
    score = _clamp01(per_1k / 3.5 + (0.15 if total >= 2 else 0))
    score = _clamp01(score)
    detail = (
        f"{total} \"not X, but Y\" / \"isn't X, it's Y\" constructions. "
        + (
            "Antithesis cadence — one of the strongest AI tells."
            if score > 0.6
            else "Some contrastive parallelism."
            if total > 0
            else "No negative-parallelism patterns."
        )
    )
    return {"key": "antithesis", "label": "Negative parallelism", "score": score,
            "weight": 0.14, "detail": detail, "tone": _tone_for(score)}


def _vocab_signal(text: str, wc: int) -> dict:
    lower = text.lower()
    phrase_hits = 0
    for phrase in AI_PHRASES:
        escaped = re.escape(phrase)
        phrase_hits += len(re.findall(escaped, lower))

    word_set = set(AI_WORDS)
    word_hits = sum(1 for w in re.findall(r"[a-z][a-z'-]+", text, re.IGNORECASE) if w.lower() in word_set)

    per_1k = _per_k(phrase_hits * 2 + word_hits, wc)
    score = _clamp01(per_1k / 14)
    detail = (
        f"{phrase_hits} stock phrases + {word_hits} AI-favored words ({per_1k:.1f} weighted per 1k). "
        + (
            "Dense AI vocabulary."
            if score > 0.55
            else "Some AI-leaning word choices."
            if (phrase_hits + word_hits) > 0
            else "No telltale AI vocabulary."
        )
    )
    return {"key": "vocab", "label": "AI vocabulary & phrases", "score": score,
            "weight": 0.12, "detail": detail, "tone": _tone_for(score)}


def _rhetoric_signal(text: str, wc: int) -> dict:
    hits = 0
    hits += len(re.findall(r"(?:^|[.!?]\s+|\n)\s*(?:First|Second|Third|Fourth|Finally|Lastly)\b,", text))
    hits += len(re.findall(
        r"\b(?:Three|Four|Five|Several|A few|Two)\s+(?:signals|reasons|factors|things|ways|principles|pillars|trends|forces|themes)\b",
        text, re.IGNORECASE,
    ))
    hits += len(re.findall(
        r"\b(?:underscore[sd]?|highlight[s]?|reflect[s]?|signal[s]?|marks?|represents?|cement[s]?)\s+"
        r"(?:the\s+)?(?:importance|significance|need|shift|a broader|broader|how|why|that)\b",
        text, re.IGNORECASE,
    ))
    per_1k = _per_k(hits, wc)
    score = _clamp01(per_1k / 5 + (0.2 if hits >= 3 else 0))
    score = _clamp01(score)
    detail = (
        f"{hits} enumeration / significance markers. "
        + (
            "Heavy 'First/Second/Third' + 'underscores the importance' scaffolding."
            if score > 0.55
            else "Some structured signposting."
            if hits > 0
            else "Little formulaic scaffolding."
        )
    )
    return {"key": "rhetoric", "label": "Enumerated / significance framing", "score": score,
            "weight": 0.10, "detail": detail, "tone": _tone_for(score)}


def _perplexity_signal(text: str) -> dict:
    w = _words(text)
    n = len(w) or 1
    freq: dict[str, int] = {}
    for word in w:
        freq[word] = freq.get(word, 0) + 1
    entropy = 0.0
    for c in freq.values():
        p = c / n
        entropy -= p * math.log2(p)
    max_entropy = math.log2(len(freq) or 2)
    norm_entropy = entropy / max_entropy if max_entropy > 0 else 1.0
    score = _clamp01((0.97 - norm_entropy) / 0.25)
    detail = (
        f"Normalised lexical entropy {norm_entropy:.3f}. "
        + (
            "Highly predictable word choices."
            if score > 0.6
            else "Moderately predictable vocabulary."
            if score > 0.35
            else "Surprising, varied word choices."
        )
    )
    return {"key": "perplexity", "label": "Perplexity (word predictability)", "score": score,
            "weight": 0.08, "detail": detail, "tone": _tone_for(score)}


def _burstiness_signal(sentences: list[str]) -> dict:
    lens = [len(_words(s)) for s in sentences if len(_words(s)) > 0]
    if not lens:
        return {"key": "burstiness", "label": "Burstiness (sentence rhythm)", "score": 0.5,
                "weight": 0.07, "detail": "Insufficient data.", "tone": "warn"}
    mean = sum(lens) / len(lens)
    variance = sum((x - mean) ** 2 for x in lens) / len(lens)
    std = math.sqrt(variance)
    cv = std / mean if mean > 0 else 0.0
    score = _clamp01((0.5 - cv) / 0.5)
    detail = (
        f"Sentence-length variation CV {cv:.2f} (σ {std:.1f}). "
        + (
            "Very uniform rhythm."
            if score > 0.6
            else "Somewhat even pacing."
            if score > 0.35
            else "Natural mix of short and long sentences."
        )
    )
    return {"key": "burstiness", "label": "Burstiness (sentence rhythm)", "score": score,
            "weight": 0.07, "detail": detail, "tone": _tone_for(score)}


def _transition_signal(text: str) -> dict:
    w = _words(text)
    wc = len(w) or 1
    t_set = set(TRANSITIONS)
    h_set = set(HEDGES)
    t_count = sum(1 for word in w if word in t_set)
    h_count = sum(1 for word in w if word in h_set)
    t_per_1k = _per_k(t_count, wc)
    h_per_1k = _per_k(h_count, wc)
    score = _clamp01((t_per_1k / 22 + h_per_1k / 60) / 2)
    detail = (
        f"{t_per_1k:.1f} transitions & {h_per_1k:.1f} hedges per 1k. "
        + (
            "Heavy 'moreover/furthermore' cadence."
            if score > 0.55
            else "Natural connective density."
        )
    )
    return {"key": "transitions", "label": "Signposting & hedging", "score": score,
            "weight": 0.07, "detail": detail, "tone": _tone_for(score)}


def _copula_signal(text: str, wc: int) -> dict:
    hits = len(_COPULA_AVOID_RE.findall(text))
    per_1k = _per_k(hits, wc)
    score = _clamp01(per_1k / 6)
    detail = (
        f"{hits} \"serves as / represents / marks\" constructions ({per_1k:.1f} per 1k). "
        + (
            "Avoids plain 'is' for inflated verbs — an AI habit."
            if score > 0.5
            else "Normal verb usage."
        )
    )
    return {"key": "copula", "label": "Copula avoidance", "score": score,
            "weight": 0.05, "detail": detail, "tone": _tone_for(score)}


def _repetition_signal(text: str) -> dict:
    w = _words(text)
    grams: dict[str, int] = {}
    for i in range(len(w) - 2):
        g = f"{w[i]} {w[i+1]} {w[i+2]}"
        grams[g] = grams.get(g, 0) + 1
    repeated = sum(c for c in grams.values() if c >= 3)
    ratio = repeated / len(w) if w else 0.0
    score = _clamp01(ratio / 0.06)
    detail = (
        f"{ratio*100:.1f}% of words sit inside repeated 3-grams. "
        + (
            "Templated, looping structure."
            if score > 0.5
            else "Little verbatim repetition."
        )
    )
    return {"key": "repetition", "label": "Phrase repetition", "score": score,
            "weight": 0.04, "detail": detail, "tone": _tone_for(score)}


def _punchy_signal(sentences: list[str], wc: int) -> dict:
    short_decl = sum(
        1 for s in sentences
        if 2 <= len(_words(s)) <= 5 and s.strip().endswith(".")
    )
    per_1k = _per_k(short_decl, wc)
    score = _clamp01((per_1k - 2) / 8) if wc > 120 else 0.0
    detail = (
        f"{short_decl} ultra-short declarative sentences. "
        + (
            "Dramatic short-sentence cadence ('An agent acts.')."
            if score > 0.5
            else "Normal sentence lengths."
        )
    )
    return {"key": "punchy", "label": "Punchy one-liners", "score": score,
            "weight": 0.04, "detail": detail, "tone": _tone_for(score)}


def _diversity_signal(text: str) -> dict:
    w = _words(text)
    unique = len(set(w))
    ttr = unique / len(w) if w else 1.0
    expected = 0.42 if len(w) > 400 else 0.5
    score = _clamp01((expected - ttr) / expected)
    detail = (
        f"Type-token ratio {ttr:.2f} ({unique} unique / {len(w)}). "
        + (
            "Narrow, recycled vocabulary."
            if score > 0.5
            else "Rich, varied vocabulary."
        )
    )
    return {"key": "diversity", "label": "Lexical diversity", "score": score,
            "weight": 0.03, "detail": detail, "tone": _tone_for(score)}


def _human_cues(text: str, sentences: list[str], wc: int) -> dict:
    first_person = len(re.findall(r"\b(?:i|me|my|mine|myself|we|us|our|ours)\b", text, re.IGNORECASE))
    second_person = len(re.findall(r"\b(?:you|your|yours)\b", text, re.IGNORECASE))
    questions = sum(1 for s in sentences if s.strip().endswith("?"))
    exclamations = text.count("!")
    contractions = len(_CONTRACTIONS_RE.findall(text))
    informal = len(_INFORMAL_RE.findall(text))

    fp_score = _clamp01(_per_k(first_person, wc) / 25)
    sp_score = _clamp01(_per_k(second_person, wc) / 18)
    q_score = _clamp01(_per_k(questions, wc) / 6)
    ex_score = _clamp01(_per_k(exclamations, wc) / 6)
    contraction_score = _clamp01(_per_k(contractions, wc) / 14)
    informal_score = _clamp01(_per_k(informal, wc) / 8)

    strength = _clamp01(
        fp_score * 0.32
        + contraction_score * 0.2
        + informal_score * 0.18
        + q_score * 0.12
        + sp_score * 0.1
        + ex_score * 0.08
    )
    detail = (
        f"{first_person} first-person, {contractions} contractions, {questions} questions, {informal} informal markers. "
        + (
            "Strong personal/conversational voice — lowers the AI score."
            if strength > 0.5
            else "Some human voice cues."
            if strength > 0.2
            else "Few personal-voice cues."
        )
    )
    return {"strength": strength, "detail": detail}


def _plagiarism_check(text: str) -> dict:
    sentences = _split_sentences(text)

    def norm(s: str) -> str:
        return " ".join(_words(s))

    seen: dict[str, int] = {}
    for s in sentences:
        key = norm(s)
        if len(key.split()) < 6:
            continue
        seen[key] = seen.get(key, 0) + 1

    dups = sorted(
        [{"text": k, "count": c} for k, c in seen.items() if c > 1],
        key=lambda x: -x["count"],
    )[:8]

    dup_words = sum(len(d["text"].split()) * (d["count"] - 1) for d in dups)
    total = len(_words(text)) or 1
    score = round(_clamp01(dup_words / total) * 100)

    return {
        "score": score,
        "duplicate_passages": dups,
        "note": (
            "Repeated passages found within the document (self-duplication)."
            if dups
            else "No internal duplication found. Connect a web-search API key for live cross-web plagiarism matching."
        ),
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def detect_ai_signals(text: str) -> dict:
    """
    Analyze text and return an AI detection result.

    Returns:
    {
      "ai_score": 0-100,
      "verdict": "Human-written" | "Likely mixed" | "Likely AI" | "Almost certainly AI",
      "confidence": 0-100,
      "signals": [{"key": str, "label": str, "score": 0-1, "weight": float, "detail": str, "tone": "good"|"warn"|"bad"}],
      "stats": {"words": int, "sentences": int, "avg_sentence_len": float, "unique_word_ratio": float},
      "plagiarism": {"score": 0-100, "duplicate_passages": [...], "note": str}
    }
    """
    sentences = _split_sentences(text)
    w = _words(text)
    wc = len(w)

    signals = [
        _dash_signal(text, wc),
        _tricolon_signal(text, wc),
        _antithesis_signal(text, wc),
        _vocab_signal(text, wc),
        _rhetoric_signal(text, wc),
        _perplexity_signal(text),
        _burstiness_signal(sentences),
        _transition_signal(text),
        _copula_signal(text, wc),
        _repetition_signal(text),
        _punchy_signal(sentences, wc),
        _diversity_signal(text),
    ]

    total_weight = sum(s["weight"] for s in signals)
    weighted = sum(s["score"] * s["weight"] for s in signals) / (total_weight or 1)

    # Ensemble escalation
    strong = sum(1 for s in signals if s["score"] >= 0.6)
    moderate = sum(1 for s in signals if s["score"] >= 0.4)
    floor = 0.0
    if strong >= 4:
        floor = 0.9
    elif strong >= 3:
        floor = 0.8
    elif strong >= 2:
        floor = 0.66
    elif strong >= 1 and moderate >= 3:
        floor = 0.55
    elif moderate >= 4:
        floor = 0.5

    # Human cues
    human = _human_cues(text, sentences, wc)
    floor = max(0.0, floor - human["strength"] * 0.28)

    # Short text damping
    len_factor = _clamp01(wc / 120)
    blended = max(_clamp01(weighted), floor)
    damp = 0.5 + 0.5 * len_factor
    raw_score = 0.5 + (blended - 0.5) * damp
    ai_score = round(_clamp01(raw_score - human["strength"] * 0.24) * 100)

    # Human-voice display signal (weight 0)
    signals.append({
        "key": "human",
        "label": "Human-voice cues (lowers score)",
        "score": _clamp01(1 - human["strength"]),
        "weight": 0,
        "detail": human["detail"],
        "tone": "good" if human["strength"] > 0.4 else "warn" if human["strength"] > 0.2 else "bad",
    })

    # Sort by weighted contribution
    signals.sort(key=lambda s: s["score"] * s["weight"], reverse=True)

    # Verdict
    if ai_score >= 80:
        verdict = "Almost certainly AI"
    elif ai_score >= 58:
        verdict = "Likely AI"
    elif ai_score >= 38:
        verdict = "Likely mixed"
    else:
        verdict = "Human-written"

    # Stats
    sent_lens = [len(_words(s)) for s in sentences]
    mean_len = sum(sent_lens) / len(sent_lens) if sent_lens else 0.0
    unique_word_ratio = round(len(set(w)) / (wc or 1) * 100) / 100
    confidence = round(_clamp01(0.4 + len_factor * 0.45 + abs(ai_score - 50) / 110) * 100)

    return {
        "ai_score": ai_score,
        "verdict": verdict,
        "confidence": confidence,
        "signals": signals,
        "stats": {
            "words": wc,
            "sentences": len(sentences),
            "avg_sentence_len": round(mean_len * 10) / 10,
            "unique_word_ratio": unique_word_ratio,
        },
        "plagiarism": _plagiarism_check(text),
    }
