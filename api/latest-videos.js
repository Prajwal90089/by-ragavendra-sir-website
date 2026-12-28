// Returns the latest uploads of the MP's YouTube channel as JSON, for the Media section of the
// homepage. YouTube's RSS feed fails now and then for a few minutes, so this:
//   1. reads the RSS feed, trying up to three times;
//   2. if it still fails, reads the channel's Videos page instead;
//   3. if both fail, serves the last list it got (while this server instance is warm).
// A good answer is cached at Vercel's edge for 30 minutes; a failure only for a minute.
const HANDLE = "BYRaghavendraBJP";
const CHANNEL_ID = process.env.YT_CHANNEL_ID || "UC3JGZxY3WwWTPJ-_INvKjxw";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36";

let lastGood = null; // { videos, at }

const decode = (s) => s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function get(url, ms = 6000) {
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), ms);
  try {
    return await fetch(url, { signal: ac.signal, headers: { "Accept-Language": "en", "User-Agent": UA, Cookie: "CONSENT=YES+1; SOCS=CAI" } });
  } finally { clearTimeout(t); }
}

async function fromFeed() {
  let err;
  for (let i = 0; i < 3; i++) {
    try {
      const r = await get("https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID);
      if (!r.ok) throw new Error("feed " + r.status);
      const xml = await r.text();
      const videos = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].map(([, e]) => ({
        id: (e.match(/<yt:videoId>([^<]+)/) || [])[1],
        title: decode((e.match(/<title>([^<]*)/) || [, ""])[1]),
        published: (e.match(/<published>([^<]+)/) || [])[1],
        short: /\/shorts\//.test((e.match(/<link[^>]*href="([^"]+)"/) || [, ""])[1]),
      })).filter((v) => v.id);
      if (videos.length) return videos;
      throw new Error("feed empty");
    } catch (e) { err = e; await sleep(300 * (i + 1)); }
  }
  throw err;
}

// The Videos tab of the channel page: video ids and titles from the page's own data
async function fromPage() {
  const r = await get("https://www.youtube.com/@" + HANDLE + "/videos", 8000);
  if (!r.ok) throw new Error("page " + r.status);
  const html = await r.text();
  const m = html.match(/var ytInitialData = (\{[\s\S]*?\});<\/script>/);
  if (!m) throw new Error("page data not found");
  const out = [], seen = new Set();
  (function walk(o) {
    if (Array.isArray(o)) return o.forEach(walk);
    if (!o || typeof o !== "object") return;
    const v = o.videoRenderer;
    if (v && v.videoId && !seen.has(v.videoId)) {
      seen.add(v.videoId);
      out.push({ id: v.videoId, title: (v.title && v.title.runs || []).map((x) => x.text).join(""), published: "", short: false });
    }
    const l = o.lockupViewModel;
    if (l && l.contentId && l.contentType === "LOCKUP_CONTENT_TYPE_VIDEO" && !seen.has(l.contentId)) {
      seen.add(l.contentId);
      const t = l.metadata && l.metadata.lockupMetadataViewModel && l.metadata.lockupMetadataViewModel.title;
      out.push({ id: l.contentId, title: (t && t.content) || "", published: "", short: false });
    }
    for (const k in o) walk(o[k]);
  })(JSON.parse(m[1]));
  if (!out.length) throw new Error("page empty");
  return out;
}

module.exports = async (req, res) => {
  let videos = null, source = "feed";
  try { videos = await fromFeed(); }
  catch (e1) {
    try { videos = await fromPage(); source = "page"; }
    catch (e2) { if (lastGood) { videos = lastGood.videos; source = "memory"; } }
  }

  let mainTitle = "";
  const main = String((req.query && req.query.main) || "");
  if (/^[\w-]{11}$/.test(main)) {
    const hit = (videos || []).find((v) => v.id === main);
    if (hit && hit.title) mainTitle = hit.title;
    else {
      try {
        const o = await get("https://www.youtube.com/oembed?format=json&url=" +
          encodeURIComponent("https://www.youtube.com/watch?v=" + main), 4000);
        if (o.ok) mainTitle = (await o.json()).title || "";
      } catch (e) {}
    }
  }

  if (videos && videos.length) {
    if (source !== "memory") lastGood = { videos, at: Date.now() };
    res.setHeader("Cache-Control", source === "feed"
      ? "public, s-maxage=1800, stale-while-revalidate=86400"
      : "public, s-maxage=300, stale-while-revalidate=86400");
    return res.status(200).json({ channel: CHANNEL_ID, source, mainTitle, videos: videos.slice(0, 10) });
  }
  res.setHeader("Cache-Control", "public, s-maxage=60");
  res.status(502).json({ error: "YouTube did not answer", mainTitle, videos: [] });
};
