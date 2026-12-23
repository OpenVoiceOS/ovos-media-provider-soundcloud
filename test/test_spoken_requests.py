"""Requests as people say them, with a stand-in for the SoundCloud client."""
from unittest.mock import MagicMock, patch

import pytest
from mediavocab import MediaType, Release, Signals, Work

from ovos_media_provider_soundcloud import SoundcloudMediaProvider


def release(title, artist):
    return Release(work=Work(title=title, media_type=MediaType.MUSIC, credits=[
        {"entity": {"name": artist, "kind": "person"}, "role": "artist",
         "relation_role": "performer"}]), uri=f"https://soundcloud.test/{title}")


def search(title, lang="en-US", found=(), asked=None):
    client = MagicMock()
    client.search.return_value = found
    with patch("nuvem_de_som.SoundCloud", return_value=client):
        results = SoundcloudMediaProvider().search(Signals(title=title, medium=MediaType.MUSIC), lang)
    if asked is not None:
        asked += [c.args[0] for c in client.search.call_args_list]
    return results


def sent(title, lang):
    asked = []
    search(title, lang, asked=asked)
    return asked[0] if asked else None



@pytest.mark.parametrize("lang,title,query", [
    ("en-US", "queen on soundcloud", "queen"),
    ("pt-PT", "queen no soundcloud", "queen"),
    ("es-ES", "queen en soundcloud", "queen"),
    ("fr-FR", "queen sur soundcloud", "queen"),
    ("de-DE", "queen auf soundcloud", "queen"),
    ("it-IT", "queen su soundcloud", "queen"),
    ("nl-NL", "queen op soundcloud", "queen"),
    ("ca-ES", "queen en soundcloud", "queen"),
    ("gl-ES", "queen en soundcloud", "queen"),
    ("da-DK", "queen på soundcloud", "queen"),
    ("pl-PL", "queen na soundcloud", "queen"),
    ("ru-RU", "queen на soundcloud", "queen"),
    ("en-US", "soundcloud", None),
    ("en-US", "queen", "queen"),
    ("en-US", "queen on sound cloud", "queen"),
    ("en-US", "sound cloud of witnesses", "sound cloud of witnesses"),
])
def test_the_name_of_the_service_is_not_searched(lang, title, query):
    assert sent(title, lang) == query


@pytest.mark.parametrize("title,best", [
    ("thriller by michael jackson", "Thriller"),
    ("michael jackson thriller", "Thriller"),
    ("thriller", "Thriller"),
    ("oasis on soundcloud", "Wonderwall"),
])
def test_the_title_and_the_artist_give_the_score(title, best):
    found = [release("Snowman", "Sia"), release("Wonderwall", "Oasis"),
             release("Thriller", "Michael Jackson")]
    scores = {r.work.title: r.match_confidence for r in search(title, found=found)}
    assert scores.pop(best) >= 0.7
    assert max(scores.values()) <= 0.5


def test_it_serves_music():
    assert SoundcloudMediaProvider.SERVED_MEDIA == {MediaType.MUSIC}


def test_an_upload_with_more_words_in_its_title():
    """Recorded from SoundCloud, where the name of the uploader is seldom the artist."""
    found = [release("Thriller Monologue Vincent Price", "Thriller.1982"),
             release("Thriller (Music Video Version) - Michael Jackson", "Michael Jackson Not On Spotify"),
             release("Wanna Be Startin' Somethin'", "Michael Jackson")]
    best = max(search("thriller by michael jackson", found=found), key=lambda r: r.match_confidence)
    assert best.work.title == "Thriller (Music Video Version) - Michael Jackson"


def test_the_artist_wins_against_a_title_that_has_the_name():
    found = [release("Queen Death On Two Legs", "Brad James"), release("A Winter's Tale", "Queen")]
    best = max(search("queen on soundcloud", found=found), key=lambda r: r.match_confidence)
    assert best.work.title == "A Winter's Tale"


def test_a_request_with_an_apostrophe_or_without_a_word():
    found = [release("What's Up? (live 1993)", "someone")]
    assert search("what's up", found=found)[0].match_confidence >= 0.8
    assert search("!!!", found=found)[0].match_confidence < 0.5


def test_it_searches_again_with_the_name_when_nothing_fits():
    """Recorded: SoundCloud finds this song only with "on soundcloud" in the search."""
    answers = {"bohemian rhapsody": [release("Death On Two Legs", "Brad James")],
               "bohemian rhapsody on soundcloud": [release("Queen - Bohemian Rhapsody", "rizky.rilos")]}
    client = MagicMock()
    client.search.side_effect = lambda query, limit: answers[query]
    with patch("nuvem_de_som.SoundCloud", return_value=client):
        found = SoundcloudMediaProvider().search(Signals(title="bohemian rhapsody on soundcloud"), "en-US")
    assert max(found, key=lambda r: r.match_confidence).work.title == "Queen - Bohemian Rhapsody"


def test_it_searches_one_time_when_a_result_fits():
    asked = []
    search("queen on soundcloud", found=[release("A Winter's Tale", "Queen")], asked=asked)
    assert asked == ["queen"]


@pytest.mark.parametrize("title,best", [
    ("soundcloud sessions", "Soundcloud Sessions"),
    ("sessions on soundcloud", "Sessions"),
    ("sessions", "Sessions"),
    ("soundcloud thriller", "Thriller"),
])
def test_a_title_can_contain_the_name_of_the_service(title, best):
    found = [release("Sessions", "Sia"), release("Soundcloud Sessions", "Oasis"),
             release("Thriller", "Michael Jackson")]
    results = search(title, found=found)
    assert max(results, key=lambda r: r.match_confidence).work.title == best
