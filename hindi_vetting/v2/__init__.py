"""Hindi vetting v2: one data model, one document reader, one matcher. Built beside 1.x, which it does not touch."""
__version__ = "2.0.0.dev1"

from .matcher import Checker, load_checker, vet_file, vet_text  # noqa: E402,F401
