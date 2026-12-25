// Returns the latest uploads of the MP's YouTube channel as JSON, for the
// Media section of the homepage. Reads YouTube's public RSS feed; the
// response is cached at Vercel's edge for 30 minutes.
const HANDLE = "BYRaghavendraBJP";
let channelId = process.env.YT_CHANNEL_ID || "";

async function getChannelId() {
  if (channelId) return channelId;
  const r = await fetch("https://www.youtube.com/@" + HANDLE, {
    headers: { "Accept-Language": "en", "User-Agent": "Mozilla/5.0" },
  });
  const html = await r.text();
  const m = html.match(/"(?:channelId|externalId)":"(UC[\w-]{22})"/) ||
            html.match(/channel_id=(UC[\w-]{22})/);
  if (!m) throw new Error("channel id not found");
  return (channelId = m[1]);
}

const decode = (s) => s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'");

module.exports = async (req, res) => {
  try {
    const id = await getChannelId();
    const r = await fetch("https://www.youtube.com/feeds/videos.xml?channel_id=" + id);
    if (!r.ok) throw new Error("feed " + r.status);
    const xml = await r.text();
    const videos = [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].map(([, e]) => ({
      id: (e.match(/<yt:videoId>([^<]+)/) || [])[1],
      title: decode((e.match(/<title>([^<]*)/) || [, ""])[1]),
      published: (e.match(/<published>([^<]+)/) || [])[1],
      short: /\/shorts\//.test((e.match(/<link[^>]*href="([^"]+)"/) || [, ""])[1]),
    })).filter((v) => v.id);
    let mainTitle = "";
    const main = String((req.query && req.query.main) || "");
    if (/^[\w-]{11}$/.test(main)) {
      const hit = videos.find((v) => v.id === main);
      if (hit) mainTitle = hit.title;
      else {
        try {
          const o = await fetch("https://www.youtube.com/oembed?format=json&url=" +
            encodeURIComponent("https://www.youtube.com/watch?v=" + main));
          if (o.ok) mainTitle = (await o.json()).title || "";
        } catch (e) {}
      }
    }
    res.setHeader("Cache-Control", "public, s-maxage=1800, stale-while-revalidate=86400");
    res.status(200).json({ channel: id, mainTitle, videos: videos.slice(0, 10) });
  } catch (err) {
    res.setHeader("Cache-Control", "public, s-maxage=300");
    res.status(502).json({ error: String(err.message || err), videos: [] });
  }
};
