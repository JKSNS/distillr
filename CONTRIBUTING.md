# Contributing

Thanks for taking a look. distillr is small on purpose: easy to read in one
sitting, easy to extend.

## Setup

```bash
pip install -e '.[dev]'
bin/check     # runs the test suite, all offline
ruff check .
```

## Good first additions

A new source is a good place to start. Write `fetch(cfg) -> list[Item]` and call
`register("name", fetch)`; [docs/SOURCES.md](docs/SOURCES.md) has the shape and an
example. The built-in sources stick to the standard library, and it's nice if
yours can too.

A new delivery channel (email, Slack, a static site) is a `deliver_<name>(digest, cfg) -> str`
function registered in `distillr/deliver/__init__.py`.

Ranking lives in `select.py`. It's simple and has no randomness or model in it, so the
same items always give the same digest, and a change there should keep it that way.

## What a good change looks like

The base install has no third-party dependencies, so anything new goes behind an
optional extra in `pyproject.toml`. The claims in a digest are built without a
model, and models only write prose on top of them; a change that lets a model
add facts breaks the main thing distillr does. Anything with logic gets a test,
and the tests don't touch the network. Run `bin/check` and `ruff check .` before
you open a PR.
