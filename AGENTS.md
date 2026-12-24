# ovos-media-provider-soundcloud

An `opm.media.provider` plugin. It searches SoundCloud for the OCP pipeline through `nuvem_de_som`.

## Map

| Path | Content |
|---|---|
| `ovos_media_provider_soundcloud/__init__.py` | The whole plugin: `SoundcloudMediaProvider` |
| `ovos_media_provider_soundcloud/locale/<lang>/soundcloud.voc` | The words that name the service in a request |
| `ovos_media_provider_soundcloud/version.py` | The version. The release workflow writes it. Do not edit it. |
| `test/test_provider.py` | The `search()` contract, with a stand-in client |
| `test/test_spoken_requests.py` | Spoken requests, scores and the second search |
| `docs/` | User pages and `check_examples.py` |

## Set up and test

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/pytest test/
```

- `.github/workflows/build_tests.yml` runs `pytest` on `test/` through `OpenVoiceOS/gh-automations`.
- `.github/workflows/coverage.yml` runs the same tests with coverage.
- `.github/workflows/lint.yml` runs `ruff check . --exclude _gh_automations` and `actionlint`.
- `.github/workflows/license_tests.yml` and `pip_audit.yml` check the licenses and known vulnerabilities.

Check the pages against the source:

```bash
python3 docs/check_examples.py
```

## Rules that the tests enforce

- `SERVED_MEDIA` is `{MediaType.MUSIC}`.
- A request with no title and no artist makes no client.
- A client error gives an empty list.
- The name of the service leaves the search text in each language of the test list.
- A title that holds the name of the service still matches.
- When a request has one search text (`queen on soundcloud`), the provider searches one time if a
  result reaches the score limit.

## Rules for changes

- Import `nuvem_de_som` inside `search()`. The tests patch `nuvem_de_som.SoundCloud`.
- A new language needs a `soundcloud.voc` file, a row in `test/test_spoken_requests.py` and a row in
  `docs/search.md`.
- `pyproject.toml` packages `locale/*/*.voc`. A different file type needs a new pattern there.
- Use a conventional commit message. Open a pull request against `dev`.
