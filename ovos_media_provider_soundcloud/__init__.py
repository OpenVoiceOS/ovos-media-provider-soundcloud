"""SoundCloud MediaProvider plugin for OVOS.

Wraps the :mod:`nuvem_de_som` SoundCloud client and exposes SoundCloud search to
the OCP pipeline as a
:class:`~ovos_plugin_manager.templates.media_provider.MediaProvider`. Replaces
the deprecated OCP search skill ``ovos-skill-soundcloud``.

``nuvem_de_som`` already emits :class:`mediavocab.Release` objects directly from
its orchestrator's combined ``SoundCloud.search`` (tracks + set tracks + artist
tracks), so this provider is a thin routing/filtering shim over the public
search API: artist/user hits (:class:`mediavocab.Entity`) are dropped because a
MediaProvider returns playables, not identities.
"""
from os.path import dirname, join
from typing import ClassVar, Dict, List, Optional, Set

from ovos_spec_tools.resources import LocaleResources
from ovos_utils.log import LOG

from mediavocab import Entity, MediaType, Release, Signals
from mediavocab.text import fuzzy_ratio, token_sort_ratio

from ovos_plugin_manager.templates.media_provider import MediaProvider

from ovos_media_provider_soundcloud.version import __version__  # noqa: F401


# the pipeline drops a result below this one
MIN_CONFIDENCE = 0.5


def _confidence(query: str, title: str, artist: str) -> float:
    """How well ``query`` matches a title, an artist, or both together, 0.0-1.0.

    A title or an artist alone gets 0.9 at most: many songs have the name of something else.
    """
    alone = max(fuzzy_ratio(query, title), token_sort_ratio(query, title), fuzzy_ratio(query, artist))
    return max(0.9 * alone, token_sort_ratio(query, f"{title} {artist}") if artist else 0.0)


class SoundcloudMediaProvider(MediaProvider):
    """Search SoundCloud's public catalog and return playable music releases."""

    name: ClassVar[str] = "soundcloud"

    # the pipeline ranks a provider that declares no type last
    SERVED_MEDIA: ClassVar[Set[MediaType]] = {MediaType.MUSIC}

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self._locale = LocaleResources(join(dirname(__file__), "locale"))
        # max results per search, overridable via plugin config
        self.max_results: int = int(self.config.get("max_results", 10))

    def _queries(self, title: str, lang: str) -> List[str]:
        """The texts to compare with a result: "queen on soundcloud" gives ["queen"].

        Without a preposition the name can be a part of the title, so "soundcloud sessions"
        gives itself and "sessions". Nothing for the name alone.
        """
        # a language without the file uses the English one: it is a brand name
        voc_lang = lang if self._locale.voc_list("soundcloud", lang) else "en-US"
        title = " ".join(title.split())
        short = " ".join(self._locale.remove_voc(title, "soundcloud", voc_lang).split())
        with_preposition = tuple(f" {s}" for s in self._locale.voc_list("soundcloud", voc_lang)
                                 if s != "soundcloud")
        if not short or title.lower().endswith(with_preposition):
            return [short] if short else []
        return list(dict.fromkeys((title, short)))

    def search(self, signals: Signals, lang: str = "en-us", *,
               supported_playback_types: Optional[Set[str]] = None,
               blocked_genres: Optional[Set[str]] = None,
               region: Optional[str] = None,
               session_id: Optional[str] = None) -> List[Release]:
        """Search SoundCloud for ``signals.title`` (optionally scoped by
        ``signals.artist``) and return candidate :class:`Release` objects.

        Tracks and sets are returned as ``Release`` by ``nuvem_de_som``;
        artist/user identity hits (:class:`mediavocab.Entity`) are dropped — a
        MediaProvider returns playables, not identities.

        When no result fits, the search runs again with the name of the service in it:
        for some names SoundCloud finds the track only then.
        """
        artist = (signals.artist or "").strip()
        full = f"{artist} {signals.title or ''}".strip()
        queries = self._queries(signals.title or "", lang)
        if artist:
            queries = [f"{artist} {q}".strip() for q in queries or [""]]
        if not queries:
            return []

        from nuvem_de_som import SoundCloud

        found: Dict[str, Release] = {}
        try:
            sc = SoundCloud()
            for text in dict.fromkeys((*queries, full)):
                for item in sc.search(text, limit=self.max_results):
                    if isinstance(item, Release):
                        credits = item.work.credits
                        name = credits[0].entity.name if credits else ""
                        # one point less for the second text: on a tie the full title wins
                        item.match_confidence = max(
                            0.0, *(_confidence(q, item.work.title, name) - i / 100
                                   for i, q in enumerate(queries)))
                        found.setdefault(item.uri, item)
                    elif isinstance(item, Entity):
                        # artist/user identity hits are not playable
                        continue
                if text == queries[-1] and any(
                        r.match_confidence >= MIN_CONFIDENCE for r in found.values()):
                    break
        except Exception:
            LOG.exception(f"SoundCloud search failed for {full!r}")
            return []
        return list(found.values())
