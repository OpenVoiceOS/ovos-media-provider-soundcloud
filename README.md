# ovos-media-provider-soundcloud
<!-- agent-hint
covers: install, configuration and a Python example of the SoundCloud media provider plugin
source: ovos_media_provider_soundcloud/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) media provider plugin searches SoundCloud for music.
The OCP pipeline plugin loads it and calls its `search()` method.
It replaces the archived OCP skill [ovos-skill-soundcloud](https://github.com/OpenVoiceOS/ovos-skill-soundcloud).

## Install

```bash
uv pip install --prerelease=allow ovos-media-provider-soundcloud "ovos-ocp-pipeline-plugin>=1.5.0a1"
```

`--prerelease=allow` is necessary because the plugin needs prerelease versions of its packages.

Run the command in the environment that runs OpenVoiceOS, then restart OpenVoiceOS.
The plugin needs an internet connection. You give it no account and no API key.

`ovos-ocp-pipeline-plugin` 1.5.0a1 or later loads the provider and reads the media type that it declares.

## Use

Say "play queen on soundcloud".
The pipeline gives the provider the text "queen on soundcloud", and the provider searches SoundCloud for "queen".

The words "on soundcloud" do not restrict the request to this plugin.
The pipeline sends the request to the other music providers too.

[Requests and languages](docs/search.md) lists the words that the provider removes in each language.

## Configuration

Put the settings in `mycroft.conf`:

```json
{
  "media_providers": {
    "soundcloud": {
      "enabled": true,
      "max_results": 10
    }
  }
}
```

| Key | Default | Effect |
|---|---|---|
| `enabled` | `true` | `false` stops the load of this provider. |
| `max_results` | `10` | The number of tracks that the direct track search asks for. |

A search can return more results than `max_results`.
The SoundCloud client also returns tracks of accounts and of sets that match.

If `intents.ovos-ocp-pipeline-plugin` holds a `media_providers` block, the pipeline reads that block
instead of the top-level one.

## Example

This example sends requests to SoundCloud.

```python
from mediavocab import MediaType, Signals
from ovos_media_provider_soundcloud import SoundcloudMediaProvider

provider = SoundcloudMediaProvider(config={"max_results": 5})
signals = Signals(title="queen on soundcloud", medium=MediaType.MUSIC)

for release in provider.search(signals, lang="en-US"):
    print(release.match_confidence, release.work.title, release.uri)
```

Each `release.uri` is the address of a SoundCloud page, not an audio stream.
A player that cannot open a SoundCloud page cannot play the result.

## Documentation

| Page | What you get there |
|---|---|
| [Requests and languages](docs/search.md) | How a request becomes a SoundCloud search, in each language |
| [Results](docs/results.md) | The fields of a result, the score, playback and errors |
| [OVOS technical manual: ovos-media](https://openvoiceos.github.io/beta-technical-manual/ovos-media/) | The media service and the media provider plugins |

## Related projects

- [`nuvem_de_som`](https://github.com/LeMetadatarr/nuvem_de_som): the SoundCloud client that this plugin uses.
- [`mediavocab`](https://github.com/TigreGotico/mediavocab): defines the `Signals` request and the `Release` result.

You are responsible for the terms of SoundCloud.

## License

Apache-2.0. See [LICENSE](LICENSE).
