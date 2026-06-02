# email-parser-python

Parse email addresses and match local parts against known entities.

## Usage

```bash
pip install -r requirements.txt
python -m unittest test_parser -v
python generate_email_corpus.py
python bulk_test_parser.py corpus/
```

## API

```python
from parser import parse_email, normalize, find_matches, parse_and_match

parse_email("user@example.com")           # ["user", "example.com"]
normalize("John.Doe+Tag")                 # "johndoetag"
find_matches(["johnsmith", "ex.com"], ["john", "smith"])
parse_and_match("johnsmith@ex.com", ["john", "smith"])
```
