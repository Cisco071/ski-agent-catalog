"""Turn a free-text secondhand listing into a structured, agent-readable catalog record.

The fields follow the shape of the OpenAI product catalog (title, description, url,
brand, availability, price, target country, category, age group, gender) and add the
attributes a ski buyer actually filters on (length, boot size, waist width, condition).

The enrichment is deterministic (dictionaries + regular expressions) so it is cheap,
fast and fully testable. Every record also lists what is missing and the questions to
ask the seller at onboarding, following the interview finding that secondhand listings
fail with AI agents mainly because they lack structured data.
"""
from __future__ import annotations

import re
from typing import Any

from .sources import adapt

BRANDS = [
    "The North Face", "Black Crows", "Atomic", "Salomon", "Rossignol", "Volkl", "Völkl",
    "K2", "Head", "Nordica", "Blizzard", "Line", "Armada", "Burton", "Tecnica", "Lange",
    "Fischer", "Elan", "Dynastar", "Look", "Marker", "Smith", "Giro", "Oakley",
    "Patagonia", "Leki", "Dalbello", "Faction", "POC", "Tyrolia", "Arc'teryx", "Arc’teryx",
    "Arcteryx", "Scarpa", "Dynafit", "Lib Tech", "Lib-Tech", "GNU", "Jones", "CAPiTA", "Union",
    # Added after Phase 4 from development listings that had no brand.
    "Full Tilt", "Scott", "Obermeyer", "Anon", "Whitewood", "Bern", "Bolle", "Bollé", "Uvex",
    "Spyder", "Columbia", "Flylow", "Kerma", "Exel", "Arbor", "Bataleon",
]
BRAND_CANONICAL = {"völkl": "Volkl", "arc’teryx": "Arc'teryx", "arcteryx": "Arc'teryx",
                   "lib-tech": "Lib Tech", "capita": "CAPiTA", "bollé": "Bolle"}
# "Season" is a snowboard brand but also an everyday word ("used one season"), so it only
# counts when capitalised and not counted or qualified like a span of time.
_SEASON_BRAND = re.compile(r"(?<![A-Za-z])Season(?![A-Za-z])")
_SEASON_AS_TIME = re.compile(r"(?:\d+|one|two|three|a|this|last|next|per|the|full|whole|half|every|each)"
                             r"\s*$", re.IGNORECASE)

# Known models -> category. Lets the parser classify listings that never say "ski".
KNOWN_MODELS = {
    "bent": ("Bent", "skis"), "qst": ("QST", "skis"), "mantra": ("Mantra", "skis"),
    "mindbender": ("Mindbender", "skis"), "black pearl": ("Black Pearl", "skis"),
    "kore": ("Kore", "skis"), "pandora": ("Pandora", "skis"), "atris": ("Atris", "skis"),
    "ranger": ("Ranger", "skis"), "arv": ("ARV", "skis"), "m-free": ("M-Free", "skis"),
    "ripstick": ("Ripstick", "skis"), "experience": ("Experience", "skis"),
    "enforcer": ("Enforcer", "skis"), "speedmachine": ("Speedmachine", "ski boots"),
    "mach1": ("Mach1", "ski boots"), "rx": ("RX", "ski boots"),
    "shift pro": ("Shift Pro", "ski boots"), "pivot": ("Pivot", "bindings"),
    "duke": ("Duke PT", "bindings"), "custom": ("Custom", "snowboards"),
    "flight deck": ("Flight Deck", "goggles"), "powder town": ("Powder Town", "outerwear"),
}

CONDITION_ORDER = ["new", "like new", "excellent", "good", "fair", "worn"]


def _find_brand(text: str) -> str | None:
    low = text.lower()
    best = None
    for b in BRANDS:
        m = re.search(r"(?<![a-z])" + re.escape(b.lower()) + r"(?![a-z])", low)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), b)
    for m in _SEASON_BRAND.finditer(text):
        if not _SEASON_AS_TIME.search(text[:m.start()]):
            if best is None or m.start() < best[0]:
                best = (m.start(), "Season")
            break
    if not best:
        return None
    return BRAND_CANONICAL.get(best[1].lower(), best[1])


def _find_model(text: str) -> tuple[str | None, str | None]:
    low = text.lower()
    hits = []
    for key, (name, cat) in KNOWN_MODELS.items():
        m = re.search(r"(?<![a-z])" + re.escape(key) + r"(?![a-z])", low)
        if m:
            hits.append((m.start(), name, cat))
    if not hits:
        return None, None
    hits.sort()
    return hits[0][1], hits[0][2]


# Brands that make snowboard gear only, so their boots and bindings are snowboard boots and bindings.
SNOWBOARD_ONLY_BRANDS = {"Burton", "Union", "Lib Tech", "GNU", "CAPiTA"}


def _find_category(text: str, model_cat: str | None, brand: str | None = None) -> str | None:
    low = text.lower()
    if "snowboard" in low or brand in SNOWBOARD_ONLY_BRANDS:
        if re.search(r"\bboots?\b", low):
            return "snowboard boots"
        if re.search(r"\bbindings?\b", low):
            return "snowboard bindings"
    # Helmets and goggles are often sold "for snowboard or ski", so they come before snowboards.
    if re.search(r"\bhelmet", low):
        return "helmets"
    if re.search(r"\bgoggles?\b", low):
        return "goggles"
    if "snowboard" in low:
        return "snowboards"
    if re.search(r"\bpoles?\b", low):
        return "poles"
    # "Shell" alone is outerwear, but "Custom Shell" ski boots are boots.
    if re.search(r"\b(jacket|pants|bibs?)\b", low) or (
            re.search(r"\bshell\b", low) and not re.search(r"\bboots?\b|mondo", low)):
        return "outerwear"
    if re.search(r"\bboots?\b", low) or "mondo" in low:
        return "ski boots"
    # "Ski Bindings" names bindings; "Skis + ... Ski Bindings" is a pair of skis sold with bindings.
    if re.search(r"\bski bindings?\b", low) and not re.search(r"\bskis\b", low):
        return "bindings"
    if model_cat:
        return model_cat
    if re.search(r"\bskis?\b", low):
        return "skis"
    if re.search(r"\bbindings?\b", low):
        return "bindings"
    return None


def _numbers(text: str) -> list[tuple[float, str, int]]:
    """Every number with the few characters that follow it (to spot units)."""
    out = []
    for m in re.finditer(r"(?<![\d.])(\d{2,3}(?:\.5)?)(?![\d.])", text):
        out.append((float(m.group(1)), text[m.end():m.end() + 4].lower(), m.start()))
    return out


_SIZE_BUCKET = re.compile(r"(?:more|less) than [^|]*")
_RANGE = re.compile(r"\d{2,3}\s*[-–]\s*\d{2,3}\s*mm")


def _find_sizes(text: str, category: str | None) -> dict[str, Any]:
    # A marketplace size bucket ("More than 56in (140cm)") is a bound, not the size, and a
    # range such as "296-324mm" is a binding's boot-sole range, not a ski's waist.
    low = _RANGE.sub(" ", _SIZE_BUCKET.sub(" ", text.lower()))
    nums = _numbers(low)
    length = waist = mondo = brake = None
    years = {n for n, _, _ in nums if 2000 <= n <= 2030}

    if category in ("skis", "snowboards", "poles"):
        for n, after, _ in nums:
            if after.lstrip().startswith("cm"):
                length = n
                break
        if category == "skis":
            m = re.search(r"(\d{2,3})\s*(?:mm)?\s*waist", low)
            if m:
                waist = float(m.group(1))
            for n, after, _ in nums:
                if waist is None and after.lstrip().startswith("mm"):
                    waist = n
                    break
            if waist is None:
                # Model numbers such as "QST 98" or "Mindbender 99Ti" give the waist width.
                for n, after, _ in nums:
                    if 70 <= n <= 125 and n != length and not after.lstrip().startswith("cm"):
                        waist = n
                        break
        if length is None:
            lo, hi = (100, 205) if category in ("skis", "snowboards") else (80, 170)
            for n, after, _ in nums:
                if lo <= n <= hi and n != waist and n not in years and not after.lstrip().startswith("mm"):
                    if category == "skis" and n < 130 and waist is None:
                        continue
                    length = n
                    break
    if category == "bindings":
        # On ski bindings a width in mm is the brake width (it must be at least the ski's waist).
        for n, after, _ in nums:
            if after.lstrip().startswith("mm"):
                brake = n
                break
    if category == "ski boots":
        # "Mondo 18.5" beats a US size given first ("Size 12.5 / Mondo 18.5"); "size 27" is used
        # only when no mondo number is given.
        m = (re.search(r"mondo\s*(\d{2}(?:\.5)?)", low) or re.search(r"(\d{2}(?:\.5)?)\s*mondo", low)
             or re.search(r"size\s*(\d{2}(?:\.5)?)", low))
        if m:
            mondo = float(m.group(1))
        else:
            for n, _, _ in nums:
                if 15 <= n <= 33:
                    mondo = n
                    break
    as_int = lambda v: int(v) if v is not None and v == int(v) else v
    return {"length_cm": as_int(length), "waist_mm": as_int(waist), "boot_size_mondo": mondo,
            "brake_width_mm": as_int(brake)}


def _find_condition(text: str) -> str | None:
    low = text.lower()
    if "like new" in low or "never used" in low or re.search(r"worn \d+ days?", low):
        return "like new"
    if "brand new" in low or "new in box" in low or "bnib" in low:
        return "new"
    if "excellent" in low:
        return "excellent"
    if re.search(r"\b(fair|decent)\b", low) or re.search(r"\bok(ay)? (condition|shape)\b", low):
        return "fair"
    if "damage" in low or "need tune" in low or "needs tune" in low or "worn edges" in low:
        return "fair"
    if "packed out" in low or "beat up" in low or "beat-up" in low or re.search(r"\bworn\b", low):
        return "worn"
    if re.search(r"\bgood\b", low) or "lightly used" in low or "scratch" in low or "scuff" in low:
        return "good"
    return None


def _find_gender(text: str) -> str:
    low = text.lower()
    if re.search(r"\b(kids?|kid's|junior|youth|jr)\b", low):
        return "kids"
    if re.search(r"\bwom[ae]n'?s?\b", low):
        return "womens"
    # A standalone capital W after a model number or letter ("90 C W", "Cruise 95 W") marks a
    # women's model. Not "GW" (GripWalk soles) and not "W/" ("with").
    if re.search(r"(?:\d\s?|(?<![A-Za-z])[A-Z]\s)W(?![\w/'’])", text):
        return "womens"
    if re.search(r"\bmen'?s\b", low):
        return "mens"
    return "unisex"


def _find_year(text: str) -> int | None:
    m = re.search(r"\b(20[012]\d)\b", text)
    return int(m.group(1)) if m else None


def ski_style(waist_mm: float | None) -> str | None:
    if waist_mm is None:
        return None
    if waist_mm < 90:
        return "frontside"
    if waist_mm < 105:
        return "all-mountain"
    return "freeride"


def category_page_slug(rec: dict[str, Any]) -> str:
    """A stable page an agent can rely on even after a one-off listing sells."""
    cat = rec["category"] or "other"
    slug = cat.replace(" ", "-")
    if cat in ("skis", "snowboards") and rec.get("length_cm"):
        band = int(rec["length_cm"] // 10 * 10)
        slug += f"/{band}-{band + 9}cm"
        style = ski_style(rec.get("waist_mm"))
        if style:
            slug += f"/{style}"
    elif cat == "ski boots" and rec.get("boot_size_mondo"):
        slug += f"/mondo-{int(rec['boot_size_mondo'])}"
    if rec.get("gender") in ("womens", "kids"):
        slug += f"/{rec['gender']}"
    return "/c/" + slug


def _faqs(rec: dict[str, Any], text: str) -> list[dict[str, str]]:
    low = text.lower()
    faqs = []
    size_bits = []
    if rec.get("length_cm"):
        size_bits.append(f"{rec['length_cm']} cm long")
    if rec.get("waist_mm"):
        size_bits.append(f"{rec['waist_mm']} mm underfoot")
    if rec.get("boot_size_mondo"):
        size_bits.append(f"mondo size {rec['boot_size_mondo']}")
    if rec.get("brake_width_mm"):
        size_bits.append(f"{rec['brake_width_mm']} mm brake (fits skis up to that waist width)")
    faqs.append({"q": "What size is it?",
                 "a": ", ".join(size_bits) if size_bits else "The seller has not given a size yet."})
    label, source = rec.get("source_condition"), rec.get("source") or "the source"
    if rec.get("condition"):
        cond = f"Seller describes it as {rec['condition']}: \"{text}\""
    elif label == "Used":
        cond = (f"The seller marked it Used on {source} but gave no grade ({source} offers only New or Used). "
                "Ask the seller, or check the photos on the original listing.")
    elif label:
        cond = f"{source} lists it as \"{label}\", which the catalog could not place on its scale."
    else:
        cond = "The seller has not described the condition yet."
    faqs.append({"q": "What condition is it in?", "a": cond})
    if rec["category"] == "skis":
        if re.search(r"\b(without|no|w/o)\s+bindings", low):
            answer = "No, sold without bindings."
        elif re.search(r"(w/|with|incl\w*|\+|and|&)\s*[\w.\-]*\s*[\w.\-]*\s*[\w.\-]*\s*bindings|bindings included", low):
            answer = "Yes, bindings are included."
        else:
            answer = "Not stated; assume skis only."
        faqs.append({"q": "Are bindings included?", "a": answer})
    loc = rec.get("location") or ""
    if loc.endswith("(ships)"):
        shop = loc.removesuffix("(ships)").strip()
        how = f"It ships from {shop}. Buy it on the original listing page" + (
            f": {rec['original_url']}" if rec.get("original_url") else ".")
    else:
        how = f"Local pickup in {loc or 'the area given'}. Shipping is not offered unless the seller agrees."
    faqs.append({"q": "How do I get it?", "a": how})
    faqs.append({"q": "Is it still available?",
                 "a": ("Yes, as of the last catalog update." if rec["availability"] == "in_stock"
                       else f"No, it has sold. See similar items at {rec['category_page']}.")})
    return faqs


REQUIRED_FOR_AGENTS = {
    "skis": ["brand", "model", "length_cm", "waist_mm", "condition", "year"],
    "snowboards": ["brand", "model", "length_cm", "condition", "year"],
    "snowboard boots": ["brand", "model", "condition", "year"],
    "snowboard bindings": ["brand", "model", "condition"],
    "ski boots": ["brand", "model", "boot_size_mondo", "condition", "year"],
    "bindings": ["brand", "model", "condition"],
}
DEFAULT_REQUIRED = ["brand", "condition"]
SELLER_PROMPTS = {
    "brand": "What brand is it?",
    "model": "What is the exact model name (as printed on the item)?",
    "length_cm": "What length is it in cm (printed near the tail)?",
    "waist_mm": "What is the waist width in mm (often in the model name)?",
    "boot_size_mondo": "What mondo size is printed on the boot shell or liner?",
    "condition": "How would you rate the condition: new, like new, excellent, good, fair or worn?",
    "year": "What year or season was it bought?",
    "original_url": "Can you paste a link to the original product page?",
}


def enrich(raw: dict[str, Any]) -> dict[str, Any]:
    text = raw["text"].strip()
    brand = _find_brand(text)
    model, model_cat = _find_model(text)
    category = _find_category(text, model_cat, brand)
    sizes = _find_sizes(text, category)
    rec: dict[str, Any] = {
        "id": raw["id"],
        "brand": brand,
        "model": model,
        "category": category,
        "condition": _find_condition(text),
        "gender": _find_gender(text),
        "year": _find_year(text),
        **sizes,
        "price": raw["price_usd"],
        "currency": "USD",
        "availability": "in_stock" if raw.get("status", "available") == "available" else "out_of_stock",
        "target_country": "US",
        "location": raw.get("location"),
        "posted": raw.get("posted"),
        # When the catalog copied the listing; older snapshots only have "posted", which was the collection date.
        "collected": raw.get("collected") or raw.get("posted"),
        "original_url": raw.get("original_url"),
        "description": text,
        "url": f"/listing/{raw['id']}",
        "source": raw.get("source") or "seller",
        "source_condition": None,
    }
    # The source's own fields (such as a retailer's condition grade) beat the free-text guess.
    rec.update(adapt(raw))
    if rec["category"] != category:
        # The adapter corrected the category, so read the sizes again for the right kind of item.
        category = rec["category"]
        rec.update(_find_sizes(text, category))
    rec["age_group"] = "kids" if rec["gender"] == "kids" else "adult"
    rec["style"] = ski_style(rec["waist_mm"]) if category == "skis" else None
    title_bits = [brand, model,
                  {"skis": "Skis", "ski boots": "Ski Boots", "snowboards": "Snowboard"}.get(category or "", (category or "item").title())]
    if rec["length_cm"]:
        title_bits.append(f"{rec['length_cm']}cm")
    if rec["boot_size_mondo"]:
        title_bits.append(f"Mondo {rec['boot_size_mondo']}")
    if rec["brake_width_mm"]:
        title_bits.append(f"{rec['brake_width_mm']}mm brake")
    if rec["gender"] in ("womens", "kids"):
        title_bits.append(f"({rec['gender'].title()})")
    rec["title"] = " ".join(b for b in title_bits if b)
    rec["category_page"] = category_page_slug(rec)

    required = REQUIRED_FOR_AGENTS.get(category or "", DEFAULT_REQUIRED) + ["original_url"]
    if category is None:
        required = ["category"] + required
    missing = [f for f in required if rec.get(f) in (None, "")]
    rec["missing_fields"] = missing
    rec["completeness"] = round(1 - len(missing) / len(required), 2)
    rec["seller_prompts"] = [SELLER_PROMPTS[f] for f in missing if f in SELLER_PROMPTS]
    rec["faqs"] = _faqs(rec, text)
    return rec


def raw_completeness(raw: dict[str, Any]) -> float:
    """Share of the agent-required fields a raw listing exposes as structured data (before enrichment).

    A raw marketplace listing only has free text, a price, a location and a status;
    none of the product attributes are machine-readable fields.
    """
    rec = enrich(raw)
    category = rec["category"]
    required = REQUIRED_FOR_AGENTS.get(category or "", DEFAULT_REQUIRED) + ["original_url"]
    if category is None:
        required = ["category"] + required
    present = 1 if raw.get("original_url") else 0
    return round(present / len(required), 2)
