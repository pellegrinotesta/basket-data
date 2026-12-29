-- Avellino Basket Data: area staff (schemi, video, allenamenti, disponibilità, panchina, note).
-- Se avevi già eseguito la versione precedente, esegui di nuovo tutto il file: aggiunge solo ciò che manca.
-- Da eseguire una volta in Supabase: SQL Editor → New query → incolla tutto → Run.
-- Si può rieseguire senza danni.

-- 1. Chi fa parte dello staff (si gestisce solo da qui o dal Table Editor)
create table if not exists public.staff (
  email    text primary key,
  nome     text,
  added_at timestamptz not null default now()
);
alter table public.staff enable row level security;
-- chi legge e modifica l'elenco: vedi la sezione "Registrazione e amministratori" in fondo

create or replace function public.is_staff() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.staff
    where lower(email) = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;
revoke execute on function public.is_staff() from public, anon;
grant execute on function public.is_staff() to authenticated;

-- 2. Gli schemi
create table if not exists public.plays (
  id         text primary key check (char_length(id) between 1 and 60),
  name       text not null default 'Senza nome' check (char_length(name) <= 120),
  cat        text not null default '' check (char_length(cat) <= 60),
  notes      text not null default '' check (char_length(notes) <= 4000),
  def        boolean not null default false,
  frames     jsonb not null check (jsonb_typeof(frames) = 'array' and jsonb_array_length(frames) between 1 and 40),
  updated_at timestamptz not null default now(),
  updated_by uuid
);
alter table public.plays add column if not exists video text not null default '' check (char_length(video) <= 500);
alter table public.plays add column if not exists opp text not null default '' check (char_length(opp) <= 60);
alter table public.plays add column if not exists src jsonb;
alter table public.plays enable row level security;

drop policy if exists "staff legge" on public.plays;
drop policy if exists "staff crea" on public.plays;
drop policy if exists "staff modifica" on public.plays;
drop policy if exists "staff elimina" on public.plays;
create policy "staff legge"    on public.plays for select to authenticated using (public.is_staff());
create policy "staff crea"     on public.plays for insert to authenticated with check (public.is_staff());
create policy "staff modifica" on public.plays for update to authenticated using (public.is_staff()) with check (public.is_staff());
create policy "staff elimina"  on public.plays for delete to authenticated using (public.is_staff());

-- data e autore dell'ultima modifica li scrive il database, non il sito
create or replace function public.touch_play() returns trigger
language plpgsql set search_path = public as $$
begin
  new.updated_at := now();
  new.updated_by := auth.uid();
  return new;
end $$;
drop trigger if exists plays_touch on public.plays;
create trigger plays_touch before insert or update on public.plays
  for each row execute function public.touch_play();

-- 3. Dati dello staff: allenamenti, disponibilità, panchina live, note e video delle partite
create table if not exists public.staff_docs (
  coll       text not null,
  id         text not null check (char_length(id) between 1 and 60),
  data       jsonb not null check (jsonb_typeof(data) = 'object' and pg_column_size(data) <= 200000),
  updated_at timestamptz not null default now(),
  updated_by uuid,
  primary key (coll, id)
);
alter table public.staff_docs drop constraint if exists staff_docs_coll_check;
alter table public.staff_docs add constraint staff_docs_coll_check check (coll in ('sessions', 'avail', 'live', 'notes', 'clips'));
alter table public.staff_docs enable row level security;
alter table public.staff_docs replica identity full;
drop policy if exists "staff legge" on public.staff_docs;
drop policy if exists "staff crea" on public.staff_docs;
drop policy if exists "staff modifica" on public.staff_docs;
drop policy if exists "staff elimina" on public.staff_docs;
create policy "staff legge"    on public.staff_docs for select to authenticated using (public.is_staff());
create policy "staff crea"     on public.staff_docs for insert to authenticated with check (public.is_staff());
create policy "staff modifica" on public.staff_docs for update to authenticated using (public.is_staff()) with check (public.is_staff());
create policy "staff elimina"  on public.staff_docs for delete to authenticated using (public.is_staff());
drop trigger if exists staff_docs_touch on public.staff_docs;
create trigger staff_docs_touch before insert or update on public.staff_docs
  for each row execute function public.touch_play();

-- 4. Aggiornamento in tempo reale sugli altri dispositivi
do $$ begin
  alter publication supabase_realtime add table public.plays;
exception when duplicate_object then null; end $$;
do $$ begin
  alter publication supabase_realtime add table public.staff_docs;
exception when duplicate_object then null; end $$;

-- 5. Tre schemi di esempio (modificabili o cancellabili dall'app)
insert into public.plays (id, name, cat, notes, def, frames) values
  ('esempio-box', 'Box da rimessa dal fondo (esempio)', 'Rimessa da fondo', 'Esempio di partenza. Il 3 rimette; prima lettura il 5 in lunetta, seconda il 2 in angolo.', false, '[{"ball": "p3", "mv": {}, "note": "Rimessa dal fondo: box con 4 e 5 bassi, 1 e 2 ai gomiti", "pos": {"p1": [60, 50], "p2": [90, 50], "p3": [95, -7], "p4": [60, 20], "p5": [90, 20]}}, {"ball": "p3", "mv": {"p1": "cut", "p2": "screen"}, "note": "Il 2 scende a bloccare per il 5, l''1 si apre in punta come sicurezza", "pos": {"p1": [75, 100], "p2": [93, 28], "p3": [95, -7], "p4": [60, 20], "p5": [90, 20]}}, {"ball": "p5", "mv": {"p4": "cut", "p5": "cut"}, "note": "Il 5 esce dal blocco e riceve in lunetta, il 4 libera il lato", "pos": {"p1": [75, 100], "p2": [93, 28], "p3": [95, -7], "p4": [25, 12], "p5": [90, 58]}}, {"ball": "p2", "mv": {"p2": "cut", "p3": "cut"}, "note": "Il 2 esce in angolo per il tiro da 3, il 3 entra in campo", "pos": {"p1": [75, 100], "p2": [138, 10], "p3": [110, 20], "p4": [25, 12], "p5": [90, 58]}}]'::jsonb),
  ('esempio-drive-kick', '4 fuori 1 dentro – penetra e scarica (esempio)', 'Attacco a metà campo', 'Esempio di partenza. Utile contro difese che aiutano forte dal lato forte.', false, '[{"ball": "p1", "mv": {}, "note": "Spaziature 4 fuori 1 dentro, il 5 sotto canestro", "pos": {"p1": [75, 95], "p2": [22, 70], "p3": [128, 70], "p4": [12, 10], "p5": [102, 12]}}, {"ball": "p1", "mv": {"p1": "dribble", "p2": "cut", "p3": "cut"}, "note": "L''1 penetra a destra, il 3 scende verso l''angolo, il 2 riempie la punta", "pos": {"p1": [104, 50], "p2": [48, 98], "p3": [134, 25], "p4": [12, 10], "p5": [102, 12]}}, {"ball": "p3", "mv": {"p5": "cut"}, "note": "Scarico al 3 se il suo difensore aiuta sulla penetrazione", "pos": {"p1": [104, 50], "p2": [48, 98], "p3": [134, 25], "p4": [12, 10], "p5": [118, 8]}}]'::jsonb),
  ('esempio-horns', 'Horns – pick and roll centrale (esempio)', 'Attacco a metà campo', 'Esempio di partenza. Contro il cambio sistematico cercare il 5 in post contro il piccolo.', false, '[{"ball": "p1", "mv": {}, "note": "Horns: 4 e 5 ai gomiti, 2 e 3 negli angoli", "pos": {"p1": [75, 95], "p2": [12, 10], "p3": [138, 10], "p4": [55, 58], "p5": [95, 58]}}, {"ball": "p1", "mv": {"p5": "screen"}, "note": "Il 5 sale a bloccare sulla palla", "pos": {"p1": [75, 95], "p2": [12, 10], "p3": [138, 10], "p4": [55, 58], "p5": [84, 86]}}, {"ball": "p1", "mv": {"p1": "dribble", "p4": "cut", "p5": "cut"}, "note": "L''1 usa il blocco e attacca, il 5 rolla verso il ferro, il 4 si apre", "pos": {"p1": [100, 45], "p2": [12, 10], "p3": [138, 10], "p4": [40, 88], "p5": [78, 28]}}, {"ball": "p5", "mv": {}, "note": "Scarico al 5 in rollata; se la difesa chiude, palla al 4 aperto o agli angoli", "pos": {"p1": [100, 45], "p2": [12, 10], "p3": [138, 10], "p4": [40, 88], "p5": [78, 28]}}]'::jsonb)
on conflict (id) do nothing;

-- 6. Lo staff: SOSTITUISCI con gli indirizzi veri, uno per riga
insert into public.staff (email, nome) values
  ('tua-email@esempio.it', 'Rino')
on conflict (email) do nothing;
-- per aggiungere qualcuno in seguito:
--   insert into public.staff (email, nome) values ('allenatore@esempio.it', 'Nome');
-- per toglierlo:
--   delete from public.staff where email = 'allenatore@esempio.it';

-- Registrazione e amministratori
-- Chi si registra dall'app lascia una richiesta; un amministratore la approva dall'app (Staff → Gestisci lo staff).
alter table public.staff add column if not exists admin boolean not null default false;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from public.staff
    where admin and lower(email) = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;
revoke execute on function public.is_admin() from public, anon;
grant execute on function public.is_admin() to authenticated;

drop policy if exists "staff vede lo staff" on public.staff;
drop policy if exists "admin aggiunge" on public.staff;
drop policy if exists "admin modifica" on public.staff;
drop policy if exists "admin rimuove" on public.staff;
create policy "staff vede lo staff" on public.staff for select to authenticated using (public.is_staff());
create policy "admin aggiunge" on public.staff for insert to authenticated with check (public.is_admin());
create policy "admin modifica" on public.staff for update to authenticated using (public.is_admin()) with check (public.is_admin());
create policy "admin rimuove" on public.staff for delete to authenticated
  using (public.is_admin() and lower(email) <> lower(coalesce(auth.jwt() ->> 'email', '')));

create table if not exists public.staff_requests (
  email      text primary key check (char_length(email) <= 254),
  nome       text check (char_length(nome) <= 80),
  created_at timestamptz not null default now()
);
alter table public.staff_requests enable row level security;
drop policy if exists "richiesta propria" on public.staff_requests;
drop policy if exists "vede richieste" on public.staff_requests;
drop policy if exists "chiude richieste" on public.staff_requests;
create policy "richiesta propria" on public.staff_requests for insert to authenticated
  with check (lower(email) = lower(coalesce(auth.jwt() ->> 'email', '')));
create policy "vede richieste" on public.staff_requests for select to authenticated
  using (public.is_admin() or lower(email) = lower(coalesce(auth.jwt() ->> 'email', '')));
create policy "chiude richieste" on public.staff_requests for delete to authenticated
  using (public.is_admin() or lower(email) = lower(coalesce(auth.jwt() ->> 'email', '')));

-- Il primo amministratore: sostituisci l'email con la tua
-- update public.staff set admin = true where lower(email) = 'tua-email@esempio.it';

-- Permessi sulle tabelle per gli utenti entrati (le regole qui sopra decidono comunque chi vede e modifica cosa).
-- Nei progetti Supabase più recenti le tabelle create da SQL non hanno questi permessi in automatico.
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.plays, public.staff_docs, public.staff, public.staff_requests to authenticated;

-- Famiglia di gioco degli schemi (pick and roll, post basso, ...), usata per consigliare gli schemi contro un avversario
alter table public.plays add column if not exists kind text not null default '' check (char_length(kind) <= 30);

