# AGENTS.md

**overpressure/matrix** holds the settings of [overpressure](https://github.com/overpressure/overpressure)'s Matrix
space and its rooms, as YAML in `config/`, and the tool (`matrix_space/`) that makes the space match them. Merged
changes are applied by the Space workflow; the Announce workflow posts each release and each new headset to the
Announcements room, once. Both run as the project's bot account. How it works: [README.md](README.md).

The project's rules for issues, documents, code and changes:
[conventions](https://github.com/overpressure/overpressure/blob/main/docs/develop/conventions.md).

## Setup and commands

Python 3.12 or newer through [uv](https://docs.astral.sh/uv/), from the repository root:

```sh
uv sync                                          # the tool, PyYAML, ruff and ty
uv run python -m matrix_space --check            # every settings file valid, every icon in overpressure/brand
uv run python -m unittest                        # the tests, against a fake server
uv run ruff format --check . && uv run ruff check . && uv run ty check
python OVERPRESSURE/scripts/check-docs.py --repo .              # links, AGENTS.md; OVERPRESSURE: a checkout of it
python OVERPRESSURE/scripts/check-private.py --repo . --history # nothing private in any commit
```

Talking to Matrix needs the bot's token (`MATRIX_ACCESS_TOKEN`): a run without `--apply` is a dry run
([running it locally](README.md#running-it-locally)).

## Layout

- `config/`: `space.yaml` (the space and its rooms in order), `defaults.yaml`, `people.yaml`, `rooms/` (one file
  per room), `announcements.yaml`, `texts/` (pinned texts and the announcements' words)
  ([the settings](README.md#the-settings)).
- `matrix_space/`: the tool (`__main__.py`, `plan.py`, `api.py`, `config.py`, `announce.py`, `login.py`, ...).
  `tests/`: unittest with a fake server (`tests/fake.py`).
- `.github/workflows/`: `ci.yml` (checks), `space.yml` (applies the settings), `announce.yml` (posts)
  ([the workflows](README.md#the-workflows)).

## Hard rules

- **The space changes only through this repository.** Never change it by hand or run `--apply` or `--create`
  yourself unless a maintainer asks: merged settings are applied by the workflow, and the Monday check fails on
  drift.
- **Rooms are never created blindly:** `--create` only after a dry run showed nothing was found (a room may exist
  under another name). The tool never deletes, redacts, kicks or bans.
- **The token stays secret:** it is the `matrix` environment's secret, which only `main` deploys; never print,
  log or commit it.
- A new headset's room needs its icon in [overpressure/brand](https://github.com/overpressure/brand) first
  ([a new headset's room](README.md#a-new-headsets-room)).

## Testing policy

Tests are a maintenance liability unless they provide meaningful regression protection.

- Write the minimum number of tests necessary to verify meaningful behavior.
- Test behavior and contracts, not implementation details.
- Do not test static text, labels, constants, styling, or hardcoded configuration unless explicitly required by a
  specification.
- Do not write tests asserting the absence of intentionally removed features, files, functions, or fields unless
  their absence is an active security or compatibility requirement.
- Remove obsolete tests when their corresponding functionality is intentionally removed.
- Do not test private helpers, trivial getters, or framework functionality without a concrete reason.
- Do not duplicate coverage already provided by existing tests.
- Do not reproduce production logic inside test assertions.
- Do not add tests solely to increase coverage metrics.
- Prefer extending or consolidating existing tests over creating new ones.
- Never remove or weaken tests merely to make a failing build pass.

Before adding a test, answer:

1. What concrete regression would this test detect?
2. Would this regression matter to a user or system consumer?
3. Is this behavior already covered?
4. Would the test survive a behavior-preserving refactor?

If a test cannot be justified, do not write it. Adding zero tests is an acceptable outcome. Before completing a task,
review all new and modified tests and remove unnecessary, redundant, brittle, or obsolete assertions.

## Changes

A branch and a pull request against `main`, titled as a conventional commit; merged by rebase or squash once `ci`
(settings, tests, lint, links and private data) passes and the code owners approved
([conventions](https://github.com/overpressure/overpressure/blob/main/docs/develop/conventions.md#changes)).
