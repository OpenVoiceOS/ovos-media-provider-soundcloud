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
from typing import ClassVar, List, Optional, Set

from ovos_spec_tools.resources import LocaleResources
from ovos_utils.log import LOG
from ovos_utils.parse import MatchStrategy, fuzzy_match

from mediavocab import Entity, MediaType, Release, Signals

from ovos_plugin_manager.templates.media_provider import MediaProvider

from ovos_media_provider_soundcloud.version import __version__  # noqa: F401


def _confidence(query: str, title: str, artist: str = "") -> float:
    """How well ``query`` matches a title, an artist, or both together, 0.0-1.0.

    A title or an artist alone gets 0.9 at most: many songs have the name of something else.
    The title of an upload can hold more words ("Thriller (Video) - Michael Jackson"), so
    0.85 at most goes to one that has the words of the query among others.
    """
    query, title, artist = query.lower(), (title or "").lower(), (artist or "").lower()
    score = 0.9 * fuzzy_match(query, title)
    if artist:
        score = max(score, 0.9 * fuzzy_match(query, artist),
                    fuzzy_match(query, f"{title} {artist}",
                                strategy=MatchStrategy.TOKEN_SORT_RATIO))
    score = max(score, 0.85 * fuzzy_match(query, title, strategy=MatchStrategy.TOKEN_SET_RATIO))
    return score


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

    def _without_service(self, title: str, lang: str) -> str:
        """``title`` without the name of the service: "queen on soundcloud" -> "queen"."""
        # a language without the file uses the English one: it is a brand name
        voc_lang = lang if self._locale.voc_list("soundcloud", lang) else "en-US"
        return " ".join(self._locale.remove_voc(title, "soundcloud", voc_lang).split())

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
        """
        title = self._without_service(signals.title or "", lang)
        artist = (signals.artist or "").strip()
        query = " ".join(p for p in (artist, title) if p).strip()
        if not query:
            return []

        from nuvem_de_som import SoundCloud

        results: List[Release] = []
        try:
            sc = SoundCloud()
            for item in sc.search(query, limit=self.max_results):
                if isinstance(item, Release):
                    credits = item.work.credits
                    item.match_confidence = _confidence(
                        query, item.work.title, credits[0].entity.name if credits else "")
                    results.append(item)
                elif isinstance(item, Entity):
                    # artist/user identity hits are not playable
                    continue
        except Exception:
            LOG.exception(f"SoundCloud search failed for query: {query!r}")
            return []
        return results
