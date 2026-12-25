# Prototype: one data model, one matcher

A small experiment for a possible 2.0 design. It is not part of the package and changes nothing that ships.

| File | What it shows |
|---|---|
| `hv2/engine.py` | paradigms instead of suffix guessing, one normaliser, Markdown masking, senses, levels, profiles, generated 1.x register |
| `entries.sample.json` | eight entries in the new shape |
| `import_flat.py` | converts today's flat register and counts what a person still has to decide |
| `faults_today.py` | reproduces matching and grammar faults of 1.10 |
| `tests/` | tests of the prototype |

```bash
python3 -m unittest discover -s prototype/tests
python3 prototype/import_flat.py
python3 prototype/faults_today.py
```

Known limits: exact-only words from 1.x are imported without plurals; multi-word allowed phrases and the
`rules` array are not imported; YAML and JSON string extraction is not built; genders are mostly guesses.
