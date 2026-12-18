"""Citations : ce que le modèle a réellement cité, et ce qui ne peut pas l'être."""
import re

ABSTENTION = re.compile(r"absente? du corpus|ne dispose pas de cette information|aucune (information|mention)|"
                        r"ne figure pas|je ne (peux|trouve) pas|pas (d'information|trouvé|mentionné)|"
                        r"pas présente? dans les extraits|ne contiennent aucun",
                        re.IGNORECASE)

CITATION = re.compile(r"[\[【]([\d,\s]+)[\]】]")


def cited_numbers(answer):
    if not answer:
        return []
    numbers = []
    for group in CITATION.findall(answer):
        numbers.extend(int(n) for n in re.findall(r"\d+", group))
    return sorted(set(numbers))


def check_citations(answer, n_passages):
    cited = cited_numbers(answer)
    valid = [n for n in cited if 1 <= n <= n_passages]
    invalid = [n for n in cited if not (1 <= n <= n_passages)]
    return valid, invalid


def is_abstention(answer):
    return bool(ABSTENTION.search(answer or ""))
