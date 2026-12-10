"""Editorial scoring shared by the three news categories."""
import re
from datetime import timedelta

EVENT = re.compile(r"\b(?:выпустил[аи]?|представил[аи]?|открыл[аи]?|обнаружил[аи]?|запустил[аи]?|исправил[аи]?|устранил[аи]?|обновил[аи]?|отозвал[аи]?|подтвердил[аи]?|добавил[аи]?|стал[аи]? доступ\w*)\b", re.I)
PROMO = re.compile(r"\b(?:промокод\w*|спонсорский материал|партн[её]рский материал|успейте купить|вы не поверите)\b", re.I)
ANALYSIS = re.compile(r"\b(?:мой опыт|как я|как мы|руководство|пошагов\w*|туториал)\b", re.I)

# A form of "выйти" needs a nearby release subject or destination.
EXIT_VERB = r"выш(?:ел|ла|ло|ли)"
SUBJECT = r"(?:обновлени[ея]|верси[ия]|релиз(?:ы)?|прошивк[аи]|патч(?:и)?)"
MODIFIER = r"(?:(?:нов\w*|стабильн\w*|крупн\w*|очередн\w*|финальн\w*)\s+)?"
PRODUCT = r"(?-i:[A-Z][A-Za-z0-9._+-]*(?:\s+(?:[A-Z][A-Za-z0-9._+-]*|v?\d[\w.-]*)){0,4})"
RELEASE = re.compile(
    rf"\b(?:{EXIT_VERB}\s+{MODIFIER}(?:{SUBJECT}|(?:глобальн\w*\s+)?{PRODUCT})|"
    rf"(?:{SUBJECT}|{PRODUCT})\s+{EXIT_VERB}|"
    rf"{EXIT_VERB}\s+(?:из\s+(?:беты|бета-теста)|в\s+(?:релиз|ранний доступ)))\b",
    re.I,
)
IDIOM = re.compile(r"\b(?:что\s+(?:из\s+(?:этого|него|не[её])\s+)?вышло|вышло\s+из\s+строя)\b", re.I)

def is_news_event(title):
    cleaned = IDIOM.sub(" ", title)
    return bool(EVENT.search(cleaned) or RELEASE.search(cleaned))


def article_score(article, patterns, now):
    """Return a ranking score, or None if the feed item is ineligible."""
    date = article['date']
    if date is None or not now - timedelta(days=3) <= date <= now:
        return None
    title, description = article['title'], article['description']
    if len(title.split()) < 2 or PROMO.search(title + ' ' + description):
        return None
    title_matches = sum(bool(re.search(p, title, re.I)) for p in patterns)
    description_matches = sum(bool(re.search(p, description, re.I)) for p in patterns)
    if not title_matches and description_matches < 2:
        return None

    relevance = min(3 * title_matches + description_matches, 6)
    age = now - date
    freshness = int(age <= timedelta(days=1)) + int(age <= timedelta(days=2))
    return relevance + freshness + 4 * is_news_event(title) - 2 * bool(ANALYSIS.search(title))
