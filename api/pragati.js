// Returns the videos of the MP's YouTube channel whose titles start with "ಪ್ರಗತಿ ಪತ್ರ"
// (Pragati Patra), for the series page. Reads the channel's search page, which lists every
// match, not only the latest uploads; the response is cached at Vercel's edge for an hour.
const HANDLE = "byraghavendrabjp";
const QUERY = "ಪ್ರಗತಿ ಪತ್ರ";

function walk(o, out) {
  if (Array.isArray(o)) { o.forEach((x) => walk(x, out)); return out; }
  if (o && typeof o === "object") {
    if (o.videoRenderer) {
      const v = o.videoRenderer;
      out.push({
        id: v.videoId,
        title: (v.title && v.title.runs || []).map((r) => r.text).join(""),
        len: v.lengthText && v.lengthText.simpleText || "",
        ago: v.publishedTimeText && v.publishedTimeText.simpleText || "",
      });
    }
    for (const k in o) walk(o[k], out);
  }
  return out;
}

module.exports = async (req, res) => {
  try {
    const url = "https://www.youtube.com/@" + HANDLE + "/search?query=" + encodeURIComponent(QUERY);
    const r = await fetch(url, {
      headers: { "Accept-Language": "en", "User-Agent": "Mozilla/5.0", Cookie: "CONSENT=YES+1; SOCS=CAI" },
    });
    if (!r.ok) throw new Error("search " + r.status);
    const html = await r.text();
    const m = html.match(/var ytInitialData = (\{[\s\S]*?\});<\/script>/);
    if (!m) throw new Error("no data");
    const seen = new Set();
    const videos = walk(JSON.parse(m[1]), [])
      .filter((v) => v.id && !seen.has(v.id) && seen.add(v.id) && /ಪ್ರಗತಿ\s*ಪತ್ರ/.test(v.title));
    res.setHeader("Cache-Control", "s-maxage=3600, stale-while-revalidate=86400");
    res.status(200).json({ videos });
  } catch (e) {
    res.setHeader("Cache-Control", "s-maxage=300");
    res.status(502).json({ error: String(e.message || e), videos: [] });
  }
};
