"""Small offline suite. Run with python -m unittest -v tests.fixtures."""

MODULES = (
    "commitment",
    "pw4",
    "amount",
    "when",
    "form",
    "ledger",
    "pwd4_known_faults",
    "pwd5_pins",
    "pwd6_pairs",
    "pw5",
)


def load_tests(loader, tests, pattern):
    return loader.loadTestsFromNames([f"tests.test_{name}" for name in MODULES])
