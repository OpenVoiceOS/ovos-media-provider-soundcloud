# Results
<!-- agent-hint
covers: the fields of a result, the score, the order, playback and errors
source: ovos_media_provider_soundcloud/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: search.md
-->

This page tells you what `search()` returns and how the OCP pipeline uses it.

## The call

```python
search(signals, lang="en-us", *, supported_playback_types=None,
       blocked_genres=None, region=None, session_id=None)
```

The provider uses `signals.title`, `signals.artist` and `lang`.
It accepts the other arguments and does not use them.

The provider declares the media type `MUSIC`. The OCP pipeline asks it for a music request
and for a request with no media type.

## What a result holds

`search()` returns a list of `mediavocab.Release` objects. The `nuvem_de_som` client fills them.

| Field | Content |
|---|---|
| `uri` | The address of the SoundCloud page |
| `work.title` | The title on SoundCloud |
| `work.credits` | The name of the account that owns the track |
| `work.runtime` | The duration in seconds |
| `image` | The address of the artwork, or of the picture of the account when the track has no artwork |
| `match_confidence` | The score, from 0.0 to 1.0 |

The client searches in three steps: tracks of accounts that match the text, tracks of sets that match,
and then a direct track search. Each address appears one time in the list.

The client asks the SoundCloud API first. When the API fails or gives no result, the client tries
other ways to read SoundCloud. Such a result can have no account name, duration or image.

## Score

The provider compares each result with the search texts that [Requests and languages](search.md) describes.
When the title can contain the name of the service, one of these texts is the full title.
The last search, of the request as written, adds no text to the comparison.

- The comparison with the title alone, or with the account name alone, gives at most 0.9.
  Many songs have the name of something else.
- A text that matches the title and the account name together can get 1.0.
  In this comparison, the order of the words has no effect.
- When there are two search texts, a match with the second one loses 0.01. On a tie, the full title wins.

The result keeps the best score over the search texts.

| Constant | Value | Use |
|---|---|---|
| `MIN_CONFIDENCE` | `0.5` | Below this score for each result, the provider searches the request as written. |

The provider also returns results below 0.5. The OCP pipeline multiplies the score by 100.
By default it drops a result below 50 (`min_score`).

The list has the order of the searches, not the order of the score.
The OCP pipeline keeps the first 50 results of a provider.

## Playback

`uri` is the address of the SoundCloud page of the track. It is not an audio stream.
The provider adds no stream extractor prefix.
The player gets the page address, unless an installed stream extractor claims it.
A player that cannot open a SoundCloud page cannot play the result.

## Errors

If the SoundCloud client raises an error, the provider writes it to the log and returns an empty list.
It also drops the results that an earlier search of the same request found.

---
[← Prev](search.md) · [Home](index.md)
