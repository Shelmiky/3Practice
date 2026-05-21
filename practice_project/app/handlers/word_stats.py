from collections import Counter
import re


def build_word_stats(url: str, text: str, limit: int = 10) -> dict[str, object]:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    top_words = dict(Counter(words).most_common(limit))
    return {"url": url, "top_words": top_words}
