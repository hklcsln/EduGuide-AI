import re


def extract_outcomes(text: str) -> list[dict]:
    """
    Müfredat metninden kazanım kodlarını ve açıklamalarını çıkarır.

    Örnek:
    BT.5.5.1.12. Algoritma kavramını açıklar.
    """

    pattern = re.compile(
        r"(BT\.\d+\.\d+\.\d+\.\d+)\.\s+(.+?)(?=\nBT\.\d+\.\d+\.\d+\.\d+\.|\Z)",
        re.DOTALL
    )

    matches = pattern.findall(text)

    outcomes = []

    for code, description in matches:
        clean_description = " ".join(
            description.strip().split()
        )

        outcomes.append({
            "code": code,
            "description": clean_description
        })

    return outcomes


def filter_outcomes_by_topic(
    outcomes: list[dict],
    topic: str
) -> list[dict]:
    """
    Kazanımları konuya göre filtreler.
    """

    topic_lower = topic.lower()

    topic_map = {
        "algoritma": [
            "algoritma",
            "akış şeması",
            "hata ayık"
        ]
    }

    keywords = []

    for topic_name, topic_keywords in topic_map.items():
        if topic_name in topic_lower:
            keywords = topic_keywords
            break

    if not keywords:
        return outcomes

    filtered = []

    for outcome in outcomes:
        description_lower = outcome["description"].lower()

        if any(
            keyword in description_lower
            for keyword in keywords
        ):
            filtered.append(outcome)

    return filtered