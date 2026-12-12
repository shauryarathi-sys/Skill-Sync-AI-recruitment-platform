import fitz  # PyMuPDF
import spacy
import re
from pathlib import Path
from typing import Dict, List, Set
import json


# Load spaCy model (will be loaded once at module level)
_nlp = None
_skill_patterns = None


def get_nlp():
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_lg")
        except OSError:
            # Fallback to smaller model if lg not available
            _nlp = spacy.load("en_core_web_sm")
    return _nlp


def load_skill_patterns() -> Set[str]:
    """Load skill patterns from JSONL file."""
    global _skill_patterns
    if _skill_patterns is not None:
        return _skill_patterns

    _skill_patterns = set()
    patterns_file = Path(__file__).parent / "skill_patterns.jsonl"

    if patterns_file.exists():
        with open(patterns_file, "r") as f:
            for line in f:
                try:
                    pattern = json.loads(line.strip())
                    if "label" in pattern and pattern["label"] == "SKILL":
                        _skill_patterns.add(pattern["pattern"].lower())
                except json.JSONDecodeError:
                    continue

    # Add common tech skills as fallback
    if not _skill_patterns:
        _skill_patterns = {
            "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
            "react", "vue", "angular", "svelte", "next.js", "nuxt",
            "fastapi", "django", "flask", "express", "spring boot", "node.js",
            "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
            "docker", "kubernetes", "aws", "gcp", "azure", "terraform",
            "git", "ci/cd", "github actions", "gitlab ci", "jenkins",
            "machine learning", "deep learning", "nlp", "computer vision",
            "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy",
            "rest api", "graphql", "grpc", "microservices", "sql", "nosql",
        }

    return _skill_patterns


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF using PyMuPDF."""
    doc = fitz.open(file_path)
    text = ""
    for page in doc:
        text += page.get_text()
    doc.close()
    return text


def clean_text(text: str) -> str:
    """Clean extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep technical ones
    text = re.sub(r'[^\w\s\.\,\+\#\-\/\(\)]', ' ', text)
    return text.strip()


def extract_skills_spacy(text: str) -> List[str]:
    """Extract skills using spaCy NER and noun chunks."""
    nlp = get_nlp()
    skill_patterns = load_skill_patterns()

    doc = nlp(text)
    found_skills = set()

    # 1. Check noun chunks against skill patterns
    for chunk in doc.noun_chunks:
        chunk_text = chunk.text.lower().strip()
        if chunk_text in skill_patterns:
            found_skills.add(normalize_skill(chunk_text))
        # Also check sub-phrases
        words = chunk_text.split()
        for i in range(len(words)):
            for j in range(i + 1, min(i + 4, len(words) + 1)):
                phrase = " ".join(words[i:j])
                if phrase in skill_patterns:
                    found_skills.add(normalize_skill(phrase))

    # 2. Check individual tokens (for single-word skills)
    for token in doc:
        token_text = token.text.lower().strip()
        if token_text in skill_patterns:
            found_skills.add(normalize_skill(token_text))

    # 3. Check entities (ORG, PRODUCT often contain tech names)
    for ent in doc.ents:
        if ent.label_ in ("ORG", "PRODUCT", "GPE"):
            ent_text = ent.text.lower().strip()
            if ent_text in skill_patterns:
                found_skills.add(normalize_skill(ent_text))

    return sorted(list(found_skills))


def normalize_skill(skill: str) -> str:
    """Normalize skill names to canonical form."""
    skill = skill.lower().strip()

    # Common normalizations
    normalizations = {
        "react.js": "React",
        "reactjs": "React",
        "next.js": "Next.js",
        "nextjs": "Next.js",
        "vue.js": "Vue.js",
        "vuejs": "Vue.js",
        "node.js": "Node.js",
        "nodejs": "Node.js",
        "express.js": "Express.js",
        "expressjs": "Express.js",
        "django rest framework": "Django REST Framework",
        "drf": "Django REST Framework",
        "postgres": "PostgreSQL",
        "postgresql": "PostgreSQL",
        "mongo": "MongoDB",
        "mongodb": "MongoDB",
        "k8s": "Kubernetes",
        "kubernetes": "Kubernetes",
        "aws": "AWS",
        "amazon web services": "AWS",
        "gcp": "Google Cloud Platform",
        "google cloud": "Google Cloud Platform",
        "ci/cd": "CI/CD",
        "cicd": "CI/CD",
        "ml": "Machine Learning",
        "machine learning": "Machine Learning",
        "dl": "Deep Learning",
        "deep learning": "Deep Learning",
        "nlp": "Natural Language Processing",
        "natural language processing": "Natural Language Processing",
        "cv": "Computer Vision",
        "computer vision": "Computer Vision",
        "ai": "Artificial Intelligence",
        "artificial intelligence": "Artificial Intelligence",
        "rest api": "REST API",
        "restful api": "REST API",
        "graphql": "GraphQL",
        "grpc": "gRPC",
    }

    return normalizations.get(skill, skill.title())


async def parse_resume(file_path: str) -> Dict:
    """
    Parse a resume PDF and extract text and skills.
    Returns dict with 'text' and 'skills' keys.
    """
    # Extract text
    raw_text = extract_text_from_pdf(file_path)
    cleaned_text = clean_text(raw_text)

    # Extract skills
    skills = extract_skills_spacy(cleaned_text)

    return {
        "text": cleaned_text,
        "skills": skills,
    }