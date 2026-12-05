"""Location text -> normalized region and focus city.

Supports free text, Built In "City, CCC" ISO-3 codes, and multi-location lists.
Focus cities: newyork, london, berlin, amsterdam (matching Alexey's hub list).
"""
from __future__ import annotations

import re

US_STATES = (
    "AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|"
    "OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC"
)

UK = re.compile(
    r"\b(London|United[\s-]Kingdom|UK|GBR|England|Scotland|Wales|Manchester|Edinburgh|Glasgow|Bristol|Leeds|"
    r"Belfast|Birmingham|Cambridge,?[\s-](UK|England|GB|GBR)|Oxford|Reading,?[\s-](UK|England|GB|GBR))\b",
    re.I,
)
DE = re.compile(
    r"\b(Berlin|Germany|Deutschland|DEU|M(ue|ü)nchen|Munich|Hamburg|Frankfurt|K(oe|ö)ln|Cologne|Stuttgart|"
    r"D(ue|ü)sseldorf|Leipzig|Dresden|Karlsruhe|Nuremberg|N(ue|ü)rnberg|Hannover|Bonn)\b",
    re.I,
)
EU_ISO3 = r"NLD|IRL|FRA|ESP|PRT|POL|CZE|AUT|CHE|SWE|DNK|NOR|FIN|BEL|ITA|ROU|HUN|GRC|BGR|EST|LVA|LTU|LUX|SRB|HRV|SVN|SVK|UKR"
EU_OTHER = re.compile(
    rf"\b(Amsterdam|Netherlands|Rotterdam|Eindhoven|Utrecht|The[\s-]Hague|Dublin|Ireland|Cork|Galway|Paris|"
    rf"France|Lyon|Toulouse|Madrid|Barcelona|Spain|Valencia|Lisbon|Portugal|Porto|Warsaw|Poland|Krak(o|ó)w|"
    rf"Wroc(l|ł)aw|Gda(n|ń)sk|Prague|Praha|Czech|Brno|Vienna|Wien|Austria|Zurich|Z(ue|ü)rich|Switzerland|Geneva|"
    rf"Lausanne|Stockholm|Sweden|Gothenburg|Copenhagen|Denmark|Oslo|Norway|Helsinki|Finland|Brussels|"
    rf"Belgium|Antwerp|Milan|Italy|Rome|Turin|Bucharest|Romania|Cluj|Budapest|Hungary|Athens|Greece|"
    rf"Sofia|Bulgaria|Tallinn|Estonia|Riga|Latvia|Vilnius|Lithuania|Luxembourg|Belgrade|Serbia|"
    rf"Zagreb|Croatia|Ljubljana|Slovenia|Bratislava|Slovakia|Kyiv|Ukraine|EMEA|Europe|{EU_ISO3})\b",
    re.I,
)
US = re.compile(
    rf"\b(United[\s-]States|USA|US|U\.S\.|New[\s-]York|San[\s-]Francisco|Seattle|Boston|Austin|Chicago|"
    rf"Los[\s-]Angeles|Denver|Atlanta|Dallas|Houston|Miami|Washington[\s-]DC|Remote[\s-]+-?[\s-]*US)\b|"
    rf"[,\s-]({US_STATES})(\b|$)"
)
CA = re.compile(r"\b(Canada|CAN|Toronto|Vancouver|Montreal|Montr[eé]al|Ottawa|Calgary|Waterloo)\b", re.I)
IN = re.compile(r"\b(India|IND|Bengaluru|Bangalore|Hyderabad|Mumbai|Pune|Chennai|Gurgaon|Gurugram|Noida|Delhi)\b", re.I)
APAC = re.compile(r"\b(Australia|AUS|Sydney|Melbourne|Singapore|SGP|Japan|JPN|Tokyo|Korea|KOR|Seoul|New[\s-]Zealand|NZL|Philippines|PHL|Vietnam|VNM|Taiwan|TWN|Hong[\s-]Kong|HKG)\b", re.I)
LATAM = re.compile(r"\b(Brazil|Brasil|BRA|Mexico|M[eé]xico|MEX|Argentina|ARG|Colombia|COL|Chile|CHL|Peru|PER|Uruguay|URY|Costa[\s-]Rica|CRI)\b", re.I)
MEA = re.compile(r"\b(Israel|ISR|Tel[\s-]Aviv|UAE|ARE|Dubai|Abu[\s-]Dhabi|Saudi|SAU|South[\s-]Africa|ZAF|Egypt|EGY|Kenya|KEN|Nigeria|NGA|Turkey|TUR|Istanbul)\b", re.I)


def region_of_one(text: str | None) -> str:
    t = text or ""
    if UK.search(t):
        return "UK"
    if DE.search(t):
        return "DE"
    if EU_OTHER.search(t):
        return "EU"
    if US.search(t):
        return "US"
    if CA.search(t):
        return "CA"
    if IN.search(t):
        return "IN"
    if APAC.search(t):
        return "APAC"
    if LATAM.search(t):
        return "LATAM"
    if MEA.search(t):
        return "MEA"
    if re.search(r"\bremote\b", t, re.I):
        return "REMOTE"
    return ""


def resolve_regions(locations: list[str], remote: bool = False) -> tuple[str, list[str]]:
    """Return (primary_region, all_distinct_regions)."""
    found: list[str] = []
    for loc in locations:
        r = region_of_one(loc)
        if r and r not in found:
            found.append(r)
    non_remote = [r for r in found if r != "REMOTE"]
    if non_remote:
        return non_remote[0], non_remote
    if remote or "REMOTE" in found:
        return "REMOTE", ["REMOTE"]
    return "UNKNOWN", []


def city_of(text: str | None) -> str:
    t = (text or "").lower()
    if "london" in t:
        return "london"
    if "berlin" in t:
        return "berlin"
    if re.search(r"new[\s-]york|brooklyn|manhattan|\bnyc\b", t):
        return "newyork"
    if "amsterdam" in t:
        return "amsterdam"
    return ""


def cities_of(locations: list[str]) -> list[str]:
    out: list[str] = []
    for loc in locations:
        c = city_of(loc)
        if c and c not in out:
            out.append(c)
    return out
