"""
Sanskriti Data Scout Agents
Collects real-time data from GitHub Trending, Hacker News, arXiv, and Reddit.
All scrapers are async and return normalized RawSignal objects.
"""
import asyncio
import hashlib
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import structlog
import httpx
from core.models import RawSignal, SourceType

logger = structlog.get_logger()

# Shared HTTP client config
HEADERS = {
    "User-Agent": "Sanskriti-Intelligence-Bot/1.0 (Research Purpose)",
    "Accept": "application/json",
}
TIMEOUT = httpx.Timeout(30.0)


# ═══════════════════════════════════════════════════════════════
# GITHUB TRENDING SCOUT
# ═══════════════════════════════════════════════════════════════
class GitHubScout:
    """Scrape GitHub trending repositories and extract technology signals."""

    TRENDING_URL = "https://api.github.com/search/repositories"
    TOPICS_URL = "https://api.github.com/search/topics"

    TECH_QUERIES = [
        "ai agent", "retrieval augmented generation", "vector database",
        "edge ai", "federated learning", "mlops", "zero trust",
        "spatial computing", "digital twin", "autonomous robot",
        "neuromorphic", "quantum machine learning", "iot edge",
        "confidential computing", "multimodal ai", "soft robotics",
        "haptic interface", "swarm intelligence", "matter protocol",
        "post-quantum cryptography", "gaussian splatting",
    ]

    async def collect(self) -> List[RawSignal]:
        """Collect trending repos matching technology keywords."""
        signals: List[RawSignal] = []

        async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
            # Search for recently created/updated repos
            for query in self.TECH_QUERIES:
                try:
                    week_ago = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
                    params = {
                        "q": f"{query} created:>{week_ago}",
                        "sort": "stars",
                        "order": "desc",
                        "per_page": 10,
                    }
                    resp = await client.get(self.TRENDING_URL, params=params)

                    if resp.status_code == 200:
                        data = resp.json()
                        for item in data.get("items", [])[:5]:
                            signals.append(RawSignal(
                                source=SourceType.GITHUB,
                                title=item.get("full_name", ""),
                                content=item.get("description", "") or "",
                                url=item.get("html_url", ""),
                                raw_score=item.get("stargazers_count", 0),
                                metadata={
                                    "stars": item.get("stargazers_count", 0),
                                    "forks": item.get("forks_count", 0),
                                    "language": item.get("language", ""),
                                    "topics": item.get("topics", []),
                                    "open_issues": item.get("open_issues_count", 0),
                                    "watchers": item.get("watchers_count", 0),
                                },
                                timestamp=datetime.fromisoformat(
                                    item.get("created_at", datetime.utcnow().isoformat()).replace("Z", "+00:00")
                                ).replace(tzinfo=None),
                            ))
                    elif resp.status_code == 403:
                        logger.warning("GitHub rate limit hit, pausing", query=query)
                        await asyncio.sleep(10)
                    else:
                        logger.debug("GitHub search failed", status=resp.status_code, query=query)

                    await asyncio.sleep(2)  # Rate limiting

                except Exception as e:
                    logger.error("GitHub scraping error", query=query, error=str(e))

        logger.info("GitHub scout complete", signals=len(signals))
        return signals


# ═══════════════════════════════════════════════════════════════
# HACKER NEWS SCOUT
# ═══════════════════════════════════════════════════════════════
class HackerNewsScout:
    """Collect top and new stories from Hacker News Firebase API."""

    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    async def collect(self) -> List[RawSignal]:
        """Fetch top stories and filter for tech-relevant content."""
        signals: List[RawSignal] = []

        async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
            try:
                # Get top stories
                resp = await client.get(f"{self.BASE_URL}/topstories.json")
                if resp.status_code != 200:
                    return signals

                story_ids = resp.json()[:50]  # Top 50

                # Fetch story details
                tasks = [self._fetch_story(client, sid) for sid in story_ids]
                stories = await asyncio.gather(*tasks, return_exceptions=True)

                for story in stories:
                    if isinstance(story, dict) and story.get("title"):
                        signals.append(RawSignal(
                            source=SourceType.HACKERNEWS,
                            title=story.get("title", ""),
                            content=story.get("text", "") or "",
                            url=story.get("url", f"https://news.ycombinator.com/item?id={story.get('id', '')}"),
                            raw_score=story.get("score", 0),
                            metadata={
                                "score": story.get("score", 0),
                                "comments": story.get("descendants", 0),
                                "author": story.get("by", ""),
                                "hn_id": story.get("id", ""),
                            },
                            timestamp=datetime.utcfromtimestamp(story.get("time", 0))
                            if story.get("time") else datetime.utcnow(),
                        ))

            except Exception as e:
                logger.error("HN scraping error", error=str(e))

        logger.info("HackerNews scout complete", signals=len(signals))
        return signals

    async def _fetch_story(self, client: httpx.AsyncClient, story_id: int) -> Dict:
        try:
            resp = await client.get(f"{self.BASE_URL}/item/{story_id}.json")
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return {}


# ═══════════════════════════════════════════════════════════════
# ARXIV RESEARCH PAPER SCOUT
# ═══════════════════════════════════════════════════════════════
class ArxivScout:
    """Collect recent research papers from arXiv API."""

    BASE_URL = "http://export.arxiv.org/api/query"

    SEARCH_QUERIES = [
        "cat:cs.AI+AND+all:agent",
        "cat:cs.CR+AND+all:zero+trust",
        "cat:cs.RO+AND+all:autonomous",
        "cat:cs.LG+AND+all:federated+learning",
        "cat:cs.CV+AND+all:multimodal",
        "cat:cs.DC+AND+all:edge+computing",
        "cat:quant-ph+AND+all:quantum+machine+learning",
    ]

    async def collect(self) -> List[RawSignal]:
        """Search arXiv for recent papers in target domains."""
        signals: List[RawSignal] = []

        async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
            for query in self.SEARCH_QUERIES:
                try:
                    params = {
                        "search_query": query,
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                        "max_results": 10,
                    }
                    resp = await client.get(self.BASE_URL, params=params)

                    if resp.status_code == 200:
                        entries = self._parse_arxiv_xml(resp.text)
                        for entry in entries:
                            signals.append(RawSignal(
                                source=SourceType.ARXIV,
                                title=entry["title"],
                                content=entry["summary"],
                                url=entry["url"],
                                raw_score=1.0,  # arXiv papers are high-credibility
                                metadata={
                                    "authors": entry.get("authors", []),
                                    "categories": entry.get("categories", []),
                                    "published": entry.get("published", ""),
                                },
                                timestamp=datetime.fromisoformat(
                                    entry.get("published", datetime.utcnow().isoformat())[:19]
                                ) if entry.get("published") else datetime.utcnow(),
                            ))

                    await asyncio.sleep(3)  # arXiv rate limiting

                except Exception as e:
                    logger.error("arXiv scraping error", query=query, error=str(e))

        logger.info("arXiv scout complete", signals=len(signals))
        return signals

    def _parse_arxiv_xml(self, xml_text: str) -> List[Dict]:
        """Parse arXiv Atom XML response into structured data."""
        entries = []
        # Simple regex-based XML parsing (avoiding lxml dependency)
        entry_pattern = re.compile(r"<entry>(.*?)</entry>", re.DOTALL)
        title_pattern = re.compile(r"<title[^>]*>(.*?)</title>", re.DOTALL)
        summary_pattern = re.compile(r"<summary[^>]*>(.*?)</summary>", re.DOTALL)
        link_pattern = re.compile(r'<id>(.*?)</id>', re.DOTALL)
        author_pattern = re.compile(r"<name>(.*?)</name>", re.DOTALL)
        published_pattern = re.compile(r"<published>(.*?)</published>", re.DOTALL)
        category_pattern = re.compile(r'<category[^>]*term="([^"]*)"', re.DOTALL)

        for entry_match in entry_pattern.finditer(xml_text):
            entry_text = entry_match.group(1)
            title_m = title_pattern.search(entry_text)
            summary_m = summary_pattern.search(entry_text)
            link_m = link_pattern.search(entry_text)
            published_m = published_pattern.search(entry_text)
            authors = author_pattern.findall(entry_text)
            categories = category_pattern.findall(entry_text)

            if title_m:
                title = re.sub(r"\s+", " ", title_m.group(1)).strip()
                entries.append({
                    "title": title,
                    "summary": summary_m.group(1).strip() if summary_m else "",
                    "url": link_m.group(1).strip() if link_m else "",
                    "authors": authors[:5],
                    "published": published_m.group(1).strip() if published_m else "",
                    "categories": categories,
                })

        return entries


# ═══════════════════════════════════════════════════════════════
# REDDIT SCOUT
# ═══════════════════════════════════════════════════════════════
class RedditScout:
    """Collect technology discussions from technical subreddits."""

    SUBREDDITS = [
        "MachineLearning", "artificial", "programming",
        "cybersecurity", "robotics", "IOT",
        "startups", "technology", "devops",
    ]

    async def collect(self) -> List[RawSignal]:
        """Scrape top posts from technical subreddits."""
        signals: List[RawSignal] = []

        async with httpx.AsyncClient(
            headers={**HEADERS, "User-Agent": "Sanskriti-Bot/1.0"},
            timeout=TIMEOUT, follow_redirects=True,
        ) as client:
            for subreddit in self.SUBREDDITS:
                try:
                    url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=15"
                    resp = await client.get(url)

                    if resp.status_code == 200:
                        data = resp.json()
                        posts = data.get("data", {}).get("children", [])

                        for post in posts:
                            post_data = post.get("data", {})
                            if post_data.get("stickied"):
                                continue

                            signals.append(RawSignal(
                                source=SourceType.REDDIT,
                                title=post_data.get("title", ""),
                                content=post_data.get("selftext", "")[:500],
                                url=f"https://reddit.com{post_data.get('permalink', '')}",
                                raw_score=post_data.get("score", 0),
                                metadata={
                                    "subreddit": subreddit,
                                    "score": post_data.get("score", 0),
                                    "num_comments": post_data.get("num_comments", 0),
                                    "upvote_ratio": post_data.get("upvote_ratio", 0),
                                    "author": post_data.get("author", ""),
                                },
                                timestamp=datetime.utcfromtimestamp(
                                    post_data.get("created_utc", 0)
                                ) if post_data.get("created_utc") else datetime.utcnow(),
                            ))

                    await asyncio.sleep(2)

                except Exception as e:
                    logger.error("Reddit scraping error", subreddit=subreddit, error=str(e))

        logger.info("Reddit scout complete", signals=len(signals))
        return signals


# ═══════════════════════════════════════════════════════════════
# ORCHESTRATED DATA COLLECTION
# ═══════════════════════════════════════════════════════════════
class DataScoutOrchestrator:
    """Orchestrates all data scouts and returns combined signals."""

    def __init__(self):
        self.github = GitHubScout()
        self.hn = HackerNewsScout()
        self.arxiv = ArxivScout()
        self.reddit = RedditScout()

    async def collect_all(self) -> List[RawSignal]:
        """Run all scouts concurrently and merge results."""
        logger.info("Starting full data collection sweep...")

        results = await asyncio.gather(
            self.github.collect(),
            self.hn.collect(),
            self.arxiv.collect(),
            self.reddit.collect(),
            return_exceptions=True,
        )

        all_signals: List[RawSignal] = []
        source_names = ["GitHub", "HackerNews", "arXiv", "Reddit"]

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"{source_names[i]} scout failed", error=str(result))
            elif isinstance(result, list):
                all_signals.extend(result)
                logger.info(f"{source_names[i]}: {len(result)} signals")

        # Deduplicate by content hash
        seen_hashes = set()
        unique_signals = []
        for signal in all_signals:
            content_hash = hashlib.md5(
                f"{signal.title}{signal.url}".encode()
            ).hexdigest()
            if content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                unique_signals.append(signal)

        logger.info(
            "Data collection complete",
            total=len(all_signals),
            unique=len(unique_signals),
            duplicates_removed=len(all_signals) - len(unique_signals),
        )
        return unique_signals
