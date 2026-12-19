"""Curated B.Tech. CS/ECE/IT skill taxonomy and canonical extractor."""

from __future__ import annotations

import re
from collections.abc import Iterable

# Canonical lowercase skill names grouped by B.Tech. CS / ECE / IT domains.
SKILL_TAXONOMY: dict[str, tuple[str, ...]] = {
    "languages": (
        "python",
        "java",
        "c",
        "c++",
        "c#",
        "javascript",
        "typescript",
        "go",
        "rust",
        "kotlin",
        "swift",
        "sql",
        "r",
        "bash",
        "matlab",
        "scala",
        "php",
        "verilog",
        "systemverilog",
        "vhdl",
        "assembly",
    ),
    "web_and_backend": (
        "html",
        "css",
        "tailwind css",
        "react",
        "next.js",
        "vue.js",
        "angular",
        "redux",
        "node.js",
        "express.js",
        "fastapi",
        "django",
        "flask",
        "spring boot",
        ".net",
        "graphql",
        "rest api",
        "grpc",
        "websockets",
    ),
    "databases": (
        "postgresql",
        "mysql",
        "sqlite",
        "mongodb",
        "redis",
        "elasticsearch",
        "dynamodb",
        "firebase",
        "supabase",
        "sqlalchemy",
        "alembic",
        "prisma",
    ),
    "cloud_and_devops": (
        "docker",
        "kubernetes",
        "aws",
        "azure",
        "gcp",
        "linux",
        "git",
        "github actions",
        "ci/cd",
        "terraform",
        "nginx",
        "jenkins",
        "prometheus",
        "grafana",
    ),
    "data_ml_ai": (
        "numpy",
        "pandas",
        "scikit-learn",
        "pytorch",
        "tensorflow",
        "keras",
        "opencv",
        "nlp",
        "machine learning",
        "deep learning",
        "artificial intelligence",
        "computer vision",
        "llm",
        "langchain",
        "rag",
        "hugging face",
        "tf-idf",
        "matplotlib",
        "power bi",
        "tableau",
        "apache spark",
        "hadoop",
        "kafka",
        "airflow",
    ),
    "cs_fundamentals": (
        "data structures & algorithms",
        "operating systems",
        "dbms",
        "computer networks",
        "object-oriented programming",
        "system design",
        "distributed systems",
        "microservices",
        "compilers",
        "software testing",
        "unit testing",
        "pytest",
        "jest",
    ),
    "ece_and_embedded": (
        "embedded c",
        "rtos",
        "freertos",
        "arm",
        "stm32",
        "esp32",
        "arduino",
        "raspberry pi",
        "fpga",
        "asic",
        "vlsi",
        "pcb design",
        "uart",
        "spi",
        "i2c",
        "can",
        "mqtt",
        "dsp",
        "signal processing",
        "iot",
        "cadence",
        "vivado",
        "ltspice",
        "simulink",
        "microcontrollers",
        "robotics",
        "ros",
        "ros2",
    ),
}

# Case-insensitive alias -> canonical skill name.
SKILL_ALIASES: dict[str, str] = {
    # Languages
    "py": "python",
    "python3": "python",
    "cpp": "c++",
    "c plus plus": "c++",
    "csharp": "c#",
    "c sharp": "c#",
    "js": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "golang": "go",
    "go lang": "go",
    "go language": "go",
    "shell scripting": "bash",
    "shell script": "bash",
    "r programming": "r",
    "c programming": "c",
    "system verilog": "systemverilog",
    "asm": "assembly",
    # Web & backend
    "html5": "html",
    "css3": "css",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "next js": "next.js",
    "vuejs": "vue.js",
    "vue": "vue.js",
    "angularjs": "angular",
    "nodejs": "node.js",
    "node js": "node.js",
    "node": "node.js",
    "expressjs": "express.js",
    "express": "express.js",
    "fast api": "fastapi",
    "springboot": "spring boot",
    "spring-boot": "spring boot",
    "dotnet": ".net",
    "asp.net": ".net",
    "restful": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "rest apis": "rest api",
    "websocket": "websockets",
    # Databases
    "postgres": "postgresql",
    "psql": "postgresql",
    "mongo": "mongodb",
    "mongo db": "mongodb",
    "elastic search": "elasticsearch",
    "dynamo db": "dynamodb",
    "sql alchemy": "sqlalchemy",
    # Cloud & DevOps
    "k8s": "kubernetes",
    "amazon web services": "aws",
    "microsoft azure": "azure",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "unix": "linux",
    "github action": "github actions",
    "ci cd": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous delivery": "ci/cd",
    # Data, ML & AI
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "torch": "pytorch",
    "tf": "tensorflow",
    "open cv": "opencv",
    "natural language processing": "nlp",
    "llms": "llm",
    "large language models": "llm",
    "large language model": "llm",
    "retrieval augmented generation": "rag",
    "huggingface": "hugging face",
    "transformers": "hugging face",
    "tfidf": "tf-idf",
    "tf idf": "tf-idf",
    "powerbi": "power bi",
    "pyspark": "apache spark",
    "spark": "apache spark",
    "apache kafka": "kafka",
    "apache airflow": "airflow",
    # CS fundamentals
    "dsa": "data structures & algorithms",
    "data structures and algorithms": "data structures & algorithms",
    "data structures": "data structures & algorithms",
    "algorithms": "data structures & algorithms",
    "operating system": "operating systems",
    "database management system": "dbms",
    "database management systems": "dbms",
    "rdbms": "dbms",
    "computer network": "computer networks",
    "networking": "computer networks",
    "oop": "object-oriented programming",
    "oops": "object-oriented programming",
    "object oriented programming": "object-oriented programming",
    "distributed system": "distributed systems",
    "microservice": "microservices",
    "compiler design": "compilers",
    "unit tests": "unit testing",
    # ECE / Embedded / Hardware
    "embedded systems": "embedded c",
    "real-time operating system": "rtos",
    "real time operating system": "rtos",
    "free rtos": "freertos",
    "arm cortex": "arm",
    "stm 32": "stm32",
    "esp 32": "esp32",
    "rpi": "raspberry pi",
    "pcb": "pcb design",
    "printed circuit board": "pcb design",
    "can bus": "can",
    "can protocol": "can",
    "digital signal processing": "dsp",
    "internet of things": "iot",
    "xilinx vivado": "vivado",
    "microcontroller": "microcontrollers",
    "mcu": "microcontrollers",
    "ros 2": "ros2",
}

# Short/ambiguous tokens matched case-sensitively to avoid English prose false positives.
_CASE_SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("c", re.compile(r"(?<![A-Za-z0-9_+#])C(?![A-Za-z0-9_+#]|\.[A-Za-z])")),
    ("r", re.compile(r"(?<![A-Za-z0-9_+#&])R(?![A-Za-z0-9_+#&]|\.[A-Za-z])")),
    ("go", re.compile(r"(?<![A-Za-z0-9_])Go(?![A-Za-z0-9_])")),
    ("operating systems", re.compile(r"(?<![A-Za-z0-9_])OS(?![A-Za-z0-9_])")),
    ("computer networks", re.compile(r"(?<![A-Za-z0-9_])CN(?![A-Za-z0-9_])")),
    ("artificial intelligence", re.compile(r"(?<![A-Za-z0-9_])AI(?![A-Za-z0-9_])")),
    ("machine learning", re.compile(r"(?<![A-Za-z0-9_])ML(?![A-Za-z0-9_])")),
    ("can", re.compile(r"(?<![A-Za-z0-9_])CAN(?![A-Za-z0-9_])")),
)

# Skip generic case-insensitive matching for aliases handled strictly by _CASE_SENSITIVE_PATTERNS.
_CASE_SENSITIVE_SKIP = frozenset({"c", "r", "go", "can"})

SKILL_TO_CATEGORY: dict[str, str] = {
    skill: category for category, skills in SKILL_TAXONOMY.items() for skill in skills
}

ALL_CANONICAL_SKILLS: frozenset[str] = frozenset(SKILL_TO_CATEGORY.keys())


def _compile_alias_pattern(term: str) -> re.Pattern[str]:
    # Allow flexible whitespace/hyphens inside multi-word terms while preserving +, #, ., /
    escaped = re.escape(term)
    escaped = escaped.replace(r"\ ", r"[\s-]+")
    # Exclude preceding '.' (unless the term itself starts with '.', e.g. '.net')
    # so aliases like 'js'/'ts' don't false-match suffixes such as 'node.js' or 'next.js'.
    left_chars = "a-z0-9_+#" if term.startswith(".") else "a-z0-9_+#."
    return re.compile(rf"(?<![{left_chars}]){escaped}(?![a-z0-9_+#])", re.IGNORECASE)


def _build_ci_patterns() -> list[tuple[str, re.Pattern[str]]]:
    term_to_canonical: dict[str, str] = {}
    for canonical in ALL_CANONICAL_SKILLS:
        if canonical not in _CASE_SENSITIVE_SKIP:
            term_to_canonical[canonical] = canonical
    for alias, canonical in SKILL_ALIASES.items():
        term_to_canonical[alias.lower()] = canonical

    # Sort longest-first for tidy matching
    return [
        (canonical, _compile_alias_pattern(term))
        for term, canonical in sorted(
            term_to_canonical.items(), key=lambda item: len(item[0]), reverse=True
        )
    ]


_CI_PATTERNS: list[tuple[str, re.Pattern[str]]] = _build_ci_patterns()


def canonicalize_skill(skill: str) -> str:
    """Map a raw skill string or alias to its canonical lowercase representation."""
    cleaned = re.sub(r"\s+", " ", skill.strip().lower())
    if not cleaned:
        return ""
    if cleaned in ALL_CANONICAL_SKILLS:
        return cleaned
    return SKILL_ALIASES.get(cleaned, cleaned)


def normalize_skills(skills: Iterable[str]) -> list[str]:
    """Canonicalize, drop blanks, deduplicate, and sort a sequence of skills."""
    normalized = {canonicalize_skill(item) for item in skills}
    normalized.discard("")
    return sorted(normalized)


def extract_skills(text: str) -> list[str]:
    """Extract sorted canonical B.Tech. skills found in the provided text."""
    if not text or not text.strip():
        return []

    found: set[str] = set()

    for canonical, pattern in _CASE_SENSITIVE_PATTERNS:
        if pattern.search(text):
            found.add(canonical)

    for canonical, pattern in _CI_PATTERNS:
        if canonical in found:
            continue
        if pattern.search(text):
            found.add(canonical)

    return sorted(found)


def extract_skills_by_category(text: str) -> dict[str, list[str]]:
    """Return extracted skills grouped by taxonomy category (non-empty only)."""
    grouped: dict[str, list[str]] = {}
    for skill in extract_skills(text):
        category = SKILL_TO_CATEGORY.get(skill, "other")
        grouped.setdefault(category, []).append(skill)
    return grouped
