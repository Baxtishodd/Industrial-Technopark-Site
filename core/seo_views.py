from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.cache import cache_control


# ── AI / LLM crawler policy ───────────────────────────────────────────────────
#
# Two different things are controlled here and they must not be confused:
#
#   1. SEARCH / ANSWER crawlers  -> ALLOWED.  They build the index an assistant
#      cites from, or fetch a page because a user asked about it. Blocking them
#      removes the site from AI answers without any privacy benefit.
#
#   2. TRAINING crawlers         -> BLOCKED. They only harvest pages to train
#      foundation models. Blocking them does not remove the site from search or
#      from citation surfaces, because the vendors run separate opt-in crawlers
#      for that (documented per vendor below).
#
# Every user-agent name below was read from the vendor's own documentation.
# Sources were retrieved and checked when this file was written:
#
#   OpenAI      https://platform.openai.com/docs/bots
#               OAI-SearchBot  -> search index (ChatGPT search)
#               ChatGPT-User   -> user-initiated fetch (not automatic crawling)
#               GPTBot         -> "used to crawl content that may be used in
#                                 training our generative AI foundation models"
#               OAI-AdsBot     -> only visits pages submitted as ads; irrelevant
#                                 to a content site, so not listed.
#
#   Anthropic   https://support.claude.com/en/articles/8896518
#               Claude-SearchBot -> indexes content for search relevance
#               Claude-User      -> user-initiated fetch
#               ClaudeBot        -> training crawler
#               NOTE: Anthropic states that if robots.txt does NOT name
#               ClaudeBot, the general AI-training preference signal applies.
#               To actually restrict training we therefore MUST name it, which
#               the blocked group below does.
#               "Claude-Agent" appears only in Anthropic's prose about their
#               hosted browser; its own article could not be retrieved, so it is
#               deliberately NOT given a group here. It falls back to the "*"
#               group (allowed), which is the correct outcome for an
#               agent that browses on a user's behalf.
#
#   Google      https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers
#               Googlebot        -> Search, Discover, Images
#               Google-Extended  -> NOT a crawler. It is a standalone control
#                                   token for "training future generations of
#                                   Gemini models ... and for grounding".
#                                   See the note below before changing this.
#
#   Perplexity  https://docs.perplexity.ai/guides/bots
#               PerplexityBot  -> search index ("not used to crawl content for
#                                 AI foundation models")
#               Perplexity-User-> user-initiated fetch
#
#   Apple       https://support.apple.com/en-us/119829
#               Applebot          -> Spotlight, Siri, Safari search
#               Applebot-Extended -> opt-out token for Apple foundation model
#                                    training (not a crawler)
#
#   Meta        https://developers.facebook.com/docs/sharing/webmasters/web-crawlers
#               Meta-WebIndexer     -> "navigates the web to improve Meta AI
#                                      search result quality ... helps us cite
#                                      and link to your content in Meta AI's
#                                      responses"
#               meta-externalfetcher-> fetches a link at a user's request
#               Meta-ExternalAgent  -> "training foundation AI models or
#                                      improving products by indexing content"
#                                      -> training, therefore blocked.
#                                      Because Meta-WebIndexer carries the
#                                      citation path, blocking this one costs no
#                                      discoverability. To allow it instead,
#                                      move the name into AI_SEARCH_CRAWLERS.
#
#   Amazon      https://developer.amazon.com/amazonbot
#               Amzn-SearchBot -> Alexa / Amazon search, "does not crawl content
#                                 for generative AI model training"
#               Amzn-User      -> user-initiated fetch, same guarantee
#               Amazonbot      -> "may be used to train Amazon AI models"
#
#   Common Crawl
#               CCBot -> bulk dataset that many model builders train on.
#
# NOT listed on purpose (no inventing names):
#   xAI / Grok        x.ai/robots.txt ships only a generic "User-agent: *"
#   DeepSeek          deepseek.com/robots.txt ships only a generic "User-agent: *"
#   Neither vendor publishes a crawler-specific token, so a made-up
#   "GrokBot"/"DeepSeekBot" group would never be matched. Both are covered by
#   the "*" group at the top, which allows every public page.
#
#   Microsoft documents "bingbot" as the crawler that feeds the Bing index, and
#   Copilot answers are served from that same index. There is no separate
#   documented Copilot crawler token, so none is invented here.
#
# GOOGLE-EXTENDED - the one deliberate exception:
#   Google-Extended is the ONLY token that lets Gemini Apps and Vertex AI use
#   this site as grounding context at answer time, and Google does not offer a
#   way to allow grounding while refusing training - the same token covers both.
#   It is grouped with the allowed crawlers because visibility inside Gemini
#   answers is the point of this file. It has no effect on Google Search
#   inclusion or ranking (per Google's documentation). To opt out of Gemini
#   training entirely, move "Google-Extended" from AI_SEARCH_CRAWLERS into
#   AI_TRAINING_CRAWLERS - nothing else needs to change.
AI_SEARCH_CRAWLERS = (
    (
        "OpenAI - ChatGPT search index + user-initiated fetches",
        ("OAI-SearchBot", "ChatGPT-User"),
    ),
    (
        "Anthropic - Claude search index + user-initiated fetches",
        ("Claude-SearchBot", "Claude-User"),
    ),
    (
        "Google - Search, Discover, Images + Gemini grounding/answers",
        ("Googlebot", "Google-Extended"),
    ),
    (
        "Microsoft - Bing index, which also serves Copilot answers",
        ("bingbot",),
    ),
    (
        "Perplexity - search index + user-initiated fetches",
        ("PerplexityBot", "Perplexity-User"),
    ),
    (
        "Apple - Spotlight, Siri, Safari search",
        ("Applebot",),
    ),
    (
        "Meta AI - search citation + user-initiated fetches",
        ("Meta-WebIndexer", "meta-externalfetcher"),
    ),
    (
        "Amazon - Alexa search + user-initiated fetches",
        ("Amzn-SearchBot", "Amzn-User"),
    ),
)

AI_TRAINING_CRAWLERS = (
    ("OpenAI - generative AI foundation model training", ("GPTBot",)),
    ("Anthropic - AI model training (must be named explicitly)", ("ClaudeBot",)),
    ("Apple - Apple Intelligence foundation model training", ("Applebot-Extended",)),
    ("Meta - AI foundation model training / product indexing", ("Meta-ExternalAgent",)),
    ("Amazon - Amazon AI model training", ("Amazonbot",)),
    ("Common Crawl - bulk dataset used by many model builders", ("CCBot",)),
)


def _site_disallow_rules():
    """Private areas that must stay closed for every user-agent."""
    rules = ["/set-language/"]
    for code, _ in settings.LANGUAGES:
        rules.append(f"/{code}/admin/")
        rules.append(f"/{code}/panel/")
    return rules


def _group(user_agents, allow_rules, disallow_rules, comments=()):
    lines = []
    for comment in comments:
        lines.append(f"# {comment}")
    for agent in user_agents:
        lines.append(f"User-agent: {agent}")
    for path in allow_rules:
        lines.append(f"Allow: {path}")
    for path in disallow_rules:
        lines.append(f"Disallow: {path}")
    lines.append("")
    return lines


@cache_control(max_age=3600)
def robots_txt(request):
    """
    robots.txt for bunyodkoritp.uz.

    Rules of the road:
      * one group per vendor, so a human can audit a single vendor in isolation;
      * every allowed group repeats the private-area Disallows, because a
        user-agent that has its own group ignores the "*" group entirely;
      * no invented user-agent names - an unmatched line is silent dead weight.
    """
    public_allow = ["/"]
    private_disallow = _site_disallow_rules()
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))

    lines = [
        "# Bunyodkor Industrial Technopark - https://bunyodkoritp.uz",
        "#",
        "# Summary",
        "#   Public content: open to search engines, AI search/answer crawlers,",
        "#   AI assistants and user-directed agents.",
        "#   AI training-only crawlers: blocked.",
        "#   Staff areas (/<lang>/admin/, /<lang>/panel/): closed to everyone.",
        "#",
        "# All public pages exist in three languages (/uz/, /ru/, /en/) and carry",
        "# reciprocal hreflang tags; /sitemap.xml lists every language variant.",
        "",
    ]

    lines += _group(
        ["*"],
        public_allow,
        private_disallow,
        comments=(
            "Default: every crawler without its own group below, including",
            "xAI/Grok and DeepSeek who publish no crawler-specific user-agent.",
        ),
    )

    lines.append("# " + "-" * 74)
    lines.append("# AI SEARCH / ANSWER CRAWLERS - allowed")
    lines.append("# " + "-" * 74)
    lines.append("")

    for label, agents in AI_SEARCH_CRAWLERS:
        lines += _group(agents, public_allow, private_disallow, comments=(label,))

    lines.append("# " + "-" * 74)
    lines.append("# AI TRAINING CRAWLERS - blocked")
    lines.append("# These only collect pages to train foundation models. Blocking")
    lines.append("# them does not remove this site from the vendors' search or")
    lines.append("# citation surfaces, which are allowed in the section above.")
    lines.append("# " + "-" * 74)
    lines.append("")

    for label, agents in AI_TRAINING_CRAWLERS:
        lines += _group(agents, [], ["/"], comments=(label,))

    lines.append(f"Sitemap: {sitemap_url}")
    lines.append("")

    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
