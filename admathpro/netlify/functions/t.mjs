// Records one visit or click. No cookies, no IP address, nothing that identifies a person.
// Each event is stored as an empty blob whose key holds: day/event/page/source/result/device/random.
import { getStore } from "@netlify/blobs";

const EVENTS = new Set(["view", "calc", "click_playbook", "click_service", "click_order", "click_whatsapp"]);
// Key parts must not contain "/" (Netlify Blobs treats it as a folder separator), so pages are stored as "home", "service".
const clean = (v, n) => String(v || "").toLowerCase().replace(/[^a-z0-9._\-]/g, "").slice(0, n);

export default async (req) => {
  if (req.method !== "POST") return new Response("", { status: 405 });
  const ua = req.headers.get("user-agent") || "";
  if (/bot|crawl|spider|preview|headless|lighthouse|facebookexternalhit|whatsapp/i.test(ua)) return new Response(null, { status: 204 });

  let d;
  try { d = JSON.parse((await req.text()).slice(0, 2000)); } catch { return new Response("", { status: 400 }); }
  if (!d || !EVENTS.has(d.e)) return new Response("", { status: 400 });

  const path = String(d.p || "/").toLowerCase().replace(/\.html$/, "").replace(/\/index$/, "/").replace(/^\/+|\/+$/g, "");
  const page = clean(path.replace(/\//g, "-"), 60) || "home";
  const source = clean(d.s, 40) || "direct";
  const result = d.r === "loss" || d.r === "profit" ? d.r : "-";
  const device = /mobile|android|iphone|ipad/i.test(ua) ? "mobile" : "desktop";
  const day = new Date().toISOString().slice(0, 10);
  const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  const key = [day, d.e, page, source, result, device, id].join("/");

  await getStore("analytics").set(key, "");
  return new Response(null, { status: 204 });
};
