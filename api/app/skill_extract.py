from typing import List
import re

# Start with a focused skill list — expand over time.
SKILL_KEYWORDS = [
    ".net",
    "c#",
    "java",
    "javascript",
    "typescript",
    "react",
    "angular",
    "vue",
    "node",
    "express",
    "graphql",
    "rest",
    "aws",
    "azure",
    "gcp",
    "docker",
    "kubernetes",
    "postgres",
    "mysql",
    "mongodb",
    "redis",
    "python",
    "django",
    "flask",
    "rails",
    "go",
    "rust",
]


def extract_skills(text: str) -> List[str]:
    if not text:
        return []
    t = text.lower()
    found = set()
    for kw in SKILL_KEYWORDS:
        # use word boundaries for alphabetic tokens
        pattern = (
            r"\b" + re.escape(kw.strip(".")) + r"\b"
            if kw.isalpha() or kw.replace("#", "").isalpha()
            else re.escape(kw)
        )
        if re.search(pattern, t):
            found.add(kw)
    return sorted(found)
