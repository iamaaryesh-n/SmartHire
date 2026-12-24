import re

# canonical display name -> alternative surface forms
ALIASES: dict[str, list[str]] = {
    "javascript": ["js", "ecmascript", "es6"],
    "typescript": ["ts"],
    "react": ["reactjs", "react.js"],
    "vue": ["vuejs", "vue.js"],
    "node.js": ["node", "nodejs"],
    "express": ["expressjs", "express.js"],
    "postgresql": ["postgres", "psql"],
    "mongodb": ["mongo"],
    "kubernetes": ["k8s"],
    "aws": ["amazon web services"],
    "gcp": ["google cloud", "google cloud platform"],
    "azure": ["microsoft azure"],
    "scikit-learn": ["sklearn"],
    "machine learning": ["ml"],
    "nlp": ["natural language processing"],
    "go": ["golang"],
    "rest apis": ["rest api", "restful api", "restful apis", "rest", "restful"],
    "tailwind css": ["tailwind"],
    "ci/cd": ["continuous integration"],
    "c#": ["csharp"],
    "c++": ["cpp"],
    "html": ["html5"],
    "css": ["css3"],
    "jupyter": ["jupyter notebook", "jupyter notebooks"],
    "pytorch": ["torch"],
    "spark": ["apache spark"],
    "git": ["version control", "version control systems"],
    "microservices": ["microservice", "microservices architecture"],
    "nosql": ["nosql databases", "nosql database"],
    "cloud": ["cloud platform", "cloud platforms", "cloud computing"],
}


def plain_key(s: str) -> str:
    return re.sub(r"[^a-z0-9+#]", "", s.lower())  # "Node.js" -> "nodejs", "C++" -> "c++"


_CANON: dict[str, str] = {}
for _name, _alts in ALIASES.items():
    _ck = plain_key(_name)
    _CANON[_ck] = _ck
    for _alt in _alts:
        _CANON[plain_key(_alt)] = _ck


def canonical(s: str) -> str:
    k = plain_key(s)
    return _CANON.get(k, k)


def surface_forms(skill: str) -> list[str]:
    ck = canonical(skill)
    forms = [skill]
    for name, alts in ALIASES.items():
        if plain_key(name) == ck:
            forms += [name, *alts]
    seen: set[str] = set()
    out: list[str] = []
    for f in forms:
        if f.lower() not in seen:
            seen.add(f.lower())
            out.append(f)
    return out


_COMMON = {"python", "java", "ruby", "swift", "go", "rust", "spark", "data", "science", "machine",
           "learning", "software", "web", "full", "stack", "backend", "frontend", "cloud", "devops",
           "mobile", "senior", "junior"}


def is_protected(word: str) -> bool:
    """Words that look like skills or role vocabulary and must not be treated as a name."""
    k = plain_key(word)
    return k in _CANON or k in _COMMON


# A candidate who lists the child satisfies a requirement for the parent (PostgreSQL satisfies SQL).
PARENTS: dict[str, list[str]] = {
    "postgresql": ["sql"], "mysql": ["sql"], "sqlite": ["sql"], "mariadb": ["sql"], "sql server": ["sql"],
    "mongodb": ["nosql"], "cassandra": ["nosql"], "dynamodb": ["nosql"], "couchdb": ["nosql"],
    "aws": ["cloud"], "azure": ["cloud"], "gcp": ["cloud"],
}
_PARENT_KEYS = {canonical(c): {canonical(p) for p in ps} for c, ps in PARENTS.items()}


def expand_with_parents(keys: set[str]) -> set[str]:
    out = set(keys)
    for k in keys:
        out |= _PARENT_KEYS.get(k, set())
    return out
