"""Afghan Dari text processing."""

from darikit.adapt import Suggestion, suggest_adaptations
from darikit.context import ContextResult, build_context
from darikit.errors import DariKitError, InvalidOptionError, LexiconError
from darikit.explain import Explanation, explain
from darikit.lexicon import (
    Expression,
    Lexicon,
    LexiconEntry,
    LexiconMatch,
    default_lexicon,
    get_domain_terms,
    get_equivalents,
    get_examples,
    get_register,
    get_variants,
    lookup,
    search,
)
from darikit.normalize import NormalizationResult, Transformation, normalize
from darikit.tokenize import Sentence, Token, TokenKind, sentences, tokenize
from darikit.transliterate import (
    Candidate,
    TransliterationResult,
    WordTransliteration,
    transliterate,
)
from darikit.variety import Evidence, VarietyResult, detect_variety

__version__ = "0.1.0"

__all__ = [
    "Candidate",
    "ContextResult",
    "DariKitError",
    "Evidence",
    "Explanation",
    "Expression",
    "InvalidOptionError",
    "Lexicon",
    "LexiconEntry",
    "LexiconError",
    "LexiconMatch",
    "NormalizationResult",
    "Sentence",
    "Suggestion",
    "Token",
    "TokenKind",
    "Transformation",
    "TransliterationResult",
    "VarietyResult",
    "WordTransliteration",
    "build_context",
    "default_lexicon",
    "detect_variety",
    "explain",
    "get_domain_terms",
    "get_equivalents",
    "get_examples",
    "get_register",
    "get_variants",
    "lookup",
    "normalize",
    "search",
    "sentences",
    "suggest_adaptations",
    "tokenize",
    "transliterate",
]
