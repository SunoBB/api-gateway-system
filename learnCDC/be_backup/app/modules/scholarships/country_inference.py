from __future__ import annotations

import re
from typing import Optional, Tuple
from urllib.parse import urlparse


# Canonical country names mapped from aliases/keywords
ALIASES = {
    # Vietnam
    "viet nam": ("Vietnam", "VN"),
    "việt nam": ("Vietnam", "VN"),
    "vn": ("Vietnam", "VN"),
    "vietnam": ("Vietnam", "VN"),

    # United States
    "united states": ("United States", "US"),
    "usa": ("United States", "US"),
    "u.s.": ("United States", "US"),
    "america": ("United States", "US"),
    "u.s.a": ("United States", "US"),

    # United Kingdom
    "united kingdom": ("United Kingdom", "GB"),
    "uk": ("United Kingdom", "GB"),
    "u.k.": ("United Kingdom", "GB"),
    "england": ("United Kingdom", "GB"),
    "scotland": ("United Kingdom", "GB"),
    "wales": ("United Kingdom", "GB"),
    "northern ireland": ("United Kingdom", "GB"),

    # Canada
    "canada": ("Canada", "CA"),
    "ca": ("Canada", "CA"),

    # Australia
    "australia": ("Australia", "AU"),
    "aus": ("Australia", "AU"),

    # Singapore
    "singapore": ("Singapore", "SG"),
    "sg": ("Singapore", "SG"),

    # Germany
    "germany": ("Germany", "DE"),
    "deutschland": ("Germany", "DE"),
    "de": ("Germany", "DE"),

    # France
    "france": ("France", "FR"),
    "fr": ("France", "FR"),

    # Japan
    "japan": ("Japan", "JP"),
    "nihon": ("Japan", "JP"),
    "日本": ("Japan", "JP"),
    "jp": ("Japan", "JP"),

    # Korea (South)
    "korea": ("South Korea", "KR"),
    "south korea": ("South Korea", "KR"),
    "대한민국": ("South Korea", "KR"),
    "kr": ("South Korea", "KR"),

    # Netherlands
    "netherlands": ("Netherlands", "NL"),
    "holland": ("Netherlands", "NL"),
    "nl": ("Netherlands", "NL"),

    # Sweden
    "sweden": ("Sweden", "SE"),
    "se": ("Sweden", "SE"),

    # Norway
    "norway": ("Norway", "NO"),
    "no": ("Norway", "NO"),

    # Denmark
    "denmark": ("Denmark", "DK"),
    "dk": ("Denmark", "DK"),

    # Finland
    "finland": ("Finland", "FI"),
    "fi": ("Finland", "FI"),

    # Italy
    "italy": ("Italy", "IT"),
    "it": ("Italy", "IT"),

    # Spain
    "spain": ("Spain", "ES"),
    "es": ("Spain", "ES"),

    # Switzerland
    "switzerland": ("Switzerland", "CH"),
    "ch": ("Switzerland", "CH"),

    # China
    "china": ("China", "CN"),
    "cn": ("China", "CN"),

    # Taiwan
    "taiwan": ("Taiwan", "TW"),
    "tw": ("Taiwan", "TW"),

    # Hong Kong
    "hong kong": ("Hong Kong", "HK"),
    "hk": ("Hong Kong", "HK"),

    # India
    "india": ("India", "IN"),
    "in": ("India", "IN"),

    # Ireland
    "ireland": ("Ireland", "IE"),
    "ie": ("Ireland", "IE"),

    # New Zealand
    "new zealand": ("New Zealand", "NZ"),
    "nz": ("New Zealand", "NZ"),
}


# ccTLD to country
TLD_MAP = {
    "vn": ("Vietnam", "VN"),
    "uk": ("United Kingdom", "GB"),
    "gb": ("United Kingdom", "GB"),
    "us": ("United States", "US"),
    "ca": ("Canada", "CA"),
    "au": ("Australia", "AU"),
    "sg": ("Singapore", "SG"),
    "de": ("Germany", "DE"),
    "fr": ("France", "FR"),
    "jp": ("Japan", "JP"),
    "kr": ("South Korea", "KR"),
    "nl": ("Netherlands", "NL"),
    "se": ("Sweden", "SE"),
    "no": ("Norway", "NO"),
    "dk": ("Denmark", "DK"),
    "fi": ("Finland", "FI"),
    "it": ("Italy", "IT"),
    "es": ("Spain", "ES"),
    "ch": ("Switzerland", "CH"),
    "cn": ("China", "CN"),
    "tw": ("Taiwan", "TW"),
    "hk": ("Hong Kong", "HK"),
    "in": ("India", "IN"),
    "ie": ("Ireland", "IE"),
    "nz": ("New Zealand", "NZ"),
}


WORD_RE = re.compile(r"[\w\u00C0-\u024F\u1E00-\u1EFF]+", re.UNICODE)


def _match_alias(text: str) -> Optional[Tuple[str, str]]:
    lowered = text.lower()
    # Try whole-text match first
    if lowered in ALIASES:
        return ALIASES[lowered]
    # Token-wise scan to catch single-word aliases like "uk", "usa"
    for w in WORD_RE.findall(lowered):
        if w in ALIASES:
            return ALIASES[w]
    # Substring multi-word aliases
    for alias, val in ALIASES.items():
        if " " in alias and alias in lowered:
            return val
    return None


def detect_country_from_url(url: Optional[str]) -> Optional[Tuple[str, str]]:
    if not url:
        return None
    try:
        host = urlparse(url).hostname or ""
        parts = host.split(".")
        if not parts:
            return None
        tld = parts[-1].lower()
        return TLD_MAP.get(tld)
    except Exception:
        return None


def detect_country_from_text(*texts: Optional[str]) -> Optional[Tuple[str, str]]:
    for t in texts:
        if not t:
            continue
        found = _match_alias(t)
        if found:
            return found
    return None


def infer_country(
    title: Optional[str] = None,
    location: Optional[str] = None,
    description: Optional[str] = None,
    application_url: Optional[str] = None,
) -> Optional[Tuple[str, str, str]]:
    """
    Returns (country_name, iso_code, source) or None if unknown.
    Source is one of: 'location', 'title', 'description', 'url'.
    """
    # Priority: location > title > description > url
    res = detect_country_from_text(location)
    if res:
        name, code = res
        return name, code, "location"

    res = detect_country_from_text(title)
    if res:
        name, code = res
        return name, code, "title"

    res = detect_country_from_text(description)
    if res:
        name, code = res
        return name, code, "description"

    res2 = detect_country_from_url(application_url)
    if res2:
        name, code = res2
        return name, code, "url"

    return None

