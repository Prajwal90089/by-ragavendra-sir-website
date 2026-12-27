// Latest Instagram and Facebook post of the MP's accounts, for the social
// media panel on the homepage. Uses Meta's Graph API with a Page access
// token stored in the Vercel project settings as META_PAGE_TOKEN (never in
// the code). The Instagram account must be a Business or Creator account
// linked to the Facebook Page. Without a token this returns nulls, and the
// page falls back to the Facebook page embed and a follow card for Instagram.
// X needs no key: the page uses X's own embed.
const G = "https://graph.facebook.com/v21.0";

async function graph(path, token) {
  const sep = path.includes("?") ? "&" : "?";
  const r = await fetch(G + path + sep + "access_token=" + encodeURIComponent(token));
  const d = await r.json();
  if (!r.ok || d.error) throw new Error((d.error && d.error.message) || "graph " + r.status);
  return d;
}

async function facebook(pageId, token) {
  const d = await graph("/" + pageId + "/posts?limit=1&fields=message,full_picture,permalink_url,created_time,status_type", token);
  const p = (d.data || [])[0];
  if (!p) return null;
  return {
    text: p.message || "",
    image: p.full_picture || "",
    url: p.permalink_url || "https://www.facebook.com/BYRBJP",
    date: p.created_time || "",
    video: /video/.test(p.status_type || ""),
  };
}

async function instagram(igId, token) {
  const d = await graph("/" + igId + "/media?limit=1&fields=caption,media_type,media_url,thumbnail_url,permalink,timestamp", token);
  const p = (d.data || [])[0];
  if (!p) return null;
  const video = p.media_type === "VIDEO";
  return {
    text: p.caption || "",
    image: (video ? p.thumbnail_url : p.media_url) || "",
    url: p.permalink || "https://www.instagram.com/byrbjp/",
    date: p.timestamp || "",
    video,
  };
}

module.exports = async (req, res) => {
  const token = process.env.META_PAGE_TOKEN || "";
  const out = { configured: !!token, instagram: null, facebook: null };
  if (!token) {
    res.setHeader("Cache-Control", "public, s-maxage=600");
    return res.status(200).json(out);
  }
  try {
    // A Page token answers /me as the Page itself.
    const page = await graph("/me?fields=id,instagram_business_account", token);
    const igId = process.env.META_IG_ID || (page.instagram_business_account && page.instagram_business_account.id);
    const [fb, ig] = await Promise.allSettled([
      facebook(page.id, token),
      igId ? instagram(igId, token) : Promise.resolve(null),
    ]);
    out.facebook = fb.status === "fulfilled" ? fb.value : null;
    out.instagram = ig.status === "fulfilled" ? ig.value : null;
    res.setHeader("Cache-Control", "public, s-maxage=1800, stale-while-revalidate=86400");
    res.status(200).json(out);
  } catch (err) {
    res.setHeader("Cache-Control", "public, s-maxage=300");
    res.status(200).json(Object.assign(out, { error: "graph_unavailable" }));
  }
};
