// Funzione Supabase "live-feed": fa da tramite tra l'app e il flusso dati ufficiale.
// Le credenziali della licenza restano qui (segreti del progetto) e non finiscono mai nell'app.
// Risponde solo agli utenti dello staff (funzione is_staff dello schema).
//
// Segreti da impostare (Supabase → Edge Functions → Secrets):
//   LIVE_FEED_URL   indirizzo del flusso con {game} al posto dell'ID partita,
//                   per esempio https://fornitore.example/data/{game}/data.json
//   LIVE_FEED_AUTH  opzionale, intestazione di autenticazione nel formato "Nome: valore",
//                   per esempio "Authorization: Bearer xxxxx" oppure "x-api-key: xxxxx"
//
// Pubblicazione: supabase functions deploy live-feed
import { createClient } from "npm:@supabase/supabase-js@2.120.0";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "Metodo non consentito" }, 405);

  const auth = req.headers.get("Authorization") ?? "";
  const supabase = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_ANON_KEY")!, {
    global: { headers: { Authorization: auth } },
  });
  const { data: isStaff, error: staffErr } = await supabase.rpc("is_staff");
  if (staffErr || !isStaff) return json({ error: "Accesso riservato allo staff" }, 403);

  let game = "";
  try { game = String((await req.json()).game ?? ""); } catch { /* corpo non valido */ }
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(game)) return json({ error: "ID partita non valido" }, 400);

  const template = Deno.env.get("LIVE_FEED_URL");
  if (!template || !template.startsWith("https://")) return json({ error: "LIVE_FEED_URL non impostato" }, 500);
  const headers: Record<string, string> = { Accept: "application/json" };
  const extra = Deno.env.get("LIVE_FEED_AUTH");
  if (extra && extra.includes(":")) {
    const i = extra.indexOf(":");
    headers[extra.slice(0, i).trim()] = extra.slice(i + 1).trim();
  }

  const r = await fetch(template.replaceAll("{game}", encodeURIComponent(game)), { headers });
  if (!r.ok) return json({ error: `Il flusso ha risposto ${r.status}` }, 502);
  const body = await r.text();
  if (body.length > 5_000_000) return json({ error: "Risposta del flusso troppo grande" }, 502);
  try { return json(JSON.parse(body)); } catch { return json({ error: "Il flusso non ha restituito JSON" }, 502); }
});
