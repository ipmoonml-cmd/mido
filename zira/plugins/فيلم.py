# Mido ®
# Ported from Zed-Thon (فيلم.py) — JustWatch is installed in Mido's venv.
# Command: .فيلم <movie name>
# Fixes vs upstream: Config.WATCH_COUNTRY was referenced without an import
# (NameError, silently swallowed); poster/offers/scoring are now guarded.

from justwatch import JustWatch, justwatchapi

from ..Config import Config
from ..core.managers import edit_or_reply
from . import zedub

justwatchapi.__dict__["HEADER"] = {
    "User-Agent": "JustWatch client (github.com/dawoudt/JustWatchAPI)"
}

plugin_category = "البحث"


def get_stream_data(query):
    stream_data = {}
    country = getattr(Config, "WATCH_COUNTRY", None) or "IN"
    just_watch = JustWatch(country=country)
    results = just_watch.search_for_item(query=query)
    movie = results["items"][0]
    stream_data["title"] = movie["title"]
    poster = movie.get("poster")
    stream_data["movie_thumb"] = (
        "https://images.justwatch.com" + poster.replace("{profile}", "") + "s592"
        if poster
        else None
    )
    stream_data["release_year"] = movie.get("original_release_year")
    try:
        stream_data["release_date"] = movie["cinema_release_date"]
    except KeyError:
        try:
            stream_data["release_date"] = movie["localized_release_date"]
        except KeyError:
            stream_data["release_date"] = None
    stream_data["type"] = movie.get("object_type")
    available_streams = {}
    for provider in movie.get("offers") or []:
        provider_ = get_provider(provider["urls"]["standard_web"])
        available_streams[provider_] = provider["urls"]["standard_web"]
    stream_data["providers"] = available_streams
    scoring = {}
    for scorer in movie.get("scoring") or []:
        if scorer["provider_type"] == "tmdb:score":
            scoring["tmdb"] = scorer["value"]
        if scorer["provider_type"] == "imdb:score":
            scoring["imdb"] = scorer["value"]
    stream_data["score"] = scoring
    return stream_data


def pretty(name):
    if name == "play":
        name = "Google Play Movies"
    return name[0].upper() + name[1:]


def get_provider(url):
    url = url.replace("https://www.", "")
    url = url.replace("https://", "")
    url = url.replace("http://www.", "")
    url = url.replace("http://", "")
    url = url.split(".")[0]
    return url


@zedub.zed_cmd(
    pattern=r"فيلم (.*)",
    command=("فيلم", plugin_category),
    info={
        "header": "لـ البحـث عـن فيلـم وعـرض اماكـن مشاهدتـه",
        "الاستخـدام": "{tr}فيلم + اسم الفيلم بالانكلش",
    },
)
async def _(event):
    if event.fwd_from:
        return
    query = event.pattern_match.group(1)
    et = await edit_or_reply(event, "Finding Sites...")
    try:
        streams = get_stream_data(query)
    except Exception as e:
        return await et.edit(f"**Error :** `{str(e)}`")
    title = streams["title"]
    thumb_link = streams["movie_thumb"]
    release_year = streams["release_year"]
    release_date = streams["release_date"]
    scores = streams["score"]
    imdb_score = scores.get("imdb")
    tmdb_score = scores.get("tmdb")
    stream_providers = streams["providers"]
    if release_date is None:
        release_date = release_year
    output_ = f"**الاسـم:**\n`{title}`\n**سنـة الانتاج:**\n`{release_date}`"
    if imdb_score:
        output_ = output_ + f"\n**التقييم: **{imdb_score}"
    if tmdb_score:
        output_ = output_ + f"\n**آخر تقييم: **{tmdb_score}"
    output_ = output_ + "\n\n**شـاهده علـى:**\n"
    for provider, link in stream_providers.items():
        if "sonyliv" in link:
            link = link.replace(" ", "%20")
        output_ += f"[{pretty(provider)}]({link})\n"
    if thumb_link:
        await event.client.send_file(
            event.chat_id,
            caption=output_,
            file=thumb_link,
            force_document=False,
            allow_cache=False,
            silent=True,
        )
    else:
        await event.client.send_message(event.chat_id, output_)
    await et.delete()
