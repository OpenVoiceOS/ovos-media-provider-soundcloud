# Requests and languages
<!-- agent-hint
covers: the name of the service in a request, the search texts, the languages
source: ovos_media_provider_soundcloud/__init__.py, ovos_media_provider_soundcloud/locale/, test/test_spoken_requests.py
generated: no
verify: python3 docs/check_examples.py
see: results.md
-->

This page tells you which texts the provider sends to SoundCloud for a request.

## Examples

A request can name the service. The provider removes that name before it searches.

| Request title | Language | First search text |
|---|---|---|
| `queen on soundcloud` | en-US | `queen` |
| `queen on sound cloud` | en-US | `queen` |
| `queen no soundcloud` | pt-PT | `queen` |
| `queen sur soundcloud` | fr-FR | `queen` |
| `queen auf soundcloud` | de-DE | `queen` |
| `queen su soundcloud` | it-IT | `queen` |
| `queen op soundcloud` | nl-NL | `queen` |
| `queen på soundcloud` | da-DK | `queen` |
| `queen` | en-US | `queen` |
| `sound cloud of witnesses` | en-US | `sound cloud of witnesses` |
| `soundcloud` | en-US | no search |

## Search texts

The provider reads `title` and `artist` from the request.

```mermaid
flowchart TD
    A[Request title] --> B{Ends with a word<br>and the name?}
    B -- yes --> C[Search the title<br>without those words]
    B -- no --> D[Search the title, then the title<br>without the name]
    C --> E{A score of 0.5<br>or more?}
    D --> E
    E -- no --> F[Search the request as written]
    E -- yes --> G[Return the results]
    F --> G
```

- If the title ends with one of the words and the name, the provider searches only the shorter text.
- A title without the name of the service gets one search.
- If the name has a different position, it can be a part of the title. `soundcloud sessions` gives two
  searches: `soundcloud sessions` and `sessions`.
- If the request has an `artist`, the provider puts it before each search text.
  A request with only an `artist` searches for the artist.
- If no text is left, the provider returns an empty list and sends nothing to SoundCloud.
  A request for music with no title and no artist gets no result.
- If no result of these searches gets a score of 0.5 or more, the provider also searches the request
  as written, with the name of the service in it. It does this only when that text is a different one.

[Results](results.md) explains the score.

## Languages

The words for each language are in `ovos_media_provider_soundcloud/locale/<language>/soundcloud.voc`.
The provider removes a word only together with `soundcloud` or `sound cloud` after it.
It also removes `soundcloud` alone. It does not remove `sound cloud` alone.

A tag with no folder uses the nearest folder. A language with no near folder uses the `en-US` words.

| Language | Words before the name | Folder |
|---|---|---|
| pt-PT | em, no | pt-PT |
| pt-BR | em, no | pt-PT |
| es-CO | en | es-ES |
| fr-FR | sur, avec, dans, au, à, depuis | fr-FR |
| it-IT | su, in, a, con | it-IT |
| de-DE | mit, auf, per, in | de-DE |
| nl-NL | in, op, bij | nl-NL |
| da-DK | på, i | da-DK |
| kab | not supported | en-US |
| hi-IN | not supported | en-US |
| bn-IN | not supported | en-US |
| mwr | not supported | en-US |
| ca-ES | en | ca-ES |
| en-US | on, in, at, from | en-US |
| es-ES | en | es-ES |
| gl-ES | en, de | gl-ES |
| pl-PL | na, w, przy | pl-PL |
| ru-RU | на, в | ru-RU |

## Turn the provider off

For one device, set `media_providers.soundcloud.enabled` to `false`.
For one session, put `soundcloud` in the `blacklisted_skills` list of the session.

---
[Home](index.md) · [Next →](results.md)
