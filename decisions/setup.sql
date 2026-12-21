-- Run in the SQL editor of a dedicated Supabase project.
-- Replace only the two UUIDs below with the IDs from Authentication > Users.
begin;
create schema if not exists fixture_private;
revoke all on schema fixture_private from public, anon, authenticated;
create table if not exists fixture_private.members (
  name text primary key check (name in ('Matt','Rusty')),
  id uuid unique not null references auth.users(id)
);
insert into fixture_private.members(name,id) values
  ('Matt','MATT_USER_ID'),
  ('Rusty','RUSTY_USER_ID')
on conflict (name) do update set id = excluded.id;

create table if not exists fixture_private.events (
  id bigint generated always as identity primary key,
  topic text not null check(topic ~ '^[a-z0-9-]{1,64}$'),
  author text not null references fixture_private.members(name),
  action text not null check(action in ('comment','propose','agree','reopen','implement','validate')),
  body text not null check(length(body) <= 3000),
  created_at timestamptz not null default now()
);
alter table fixture_private.members enable row level security;
alter table fixture_private.events enable row level security;
revoke all on all tables in schema fixture_private from public, anon, authenticated;

create or replace function public.fixture_board()
returns jsonb language plpgsql security definer set search_path = '' as $$
declare actor text;
begin
  select name into actor from fixture_private.members where id = auth.uid();
  if actor is null then raise exception 'Access denied' using errcode='42501'; end if;
  return jsonb_build_object('name',actor,
    'events',coalesce((select jsonb_agg(to_jsonb(e) order by e.id)
                       from fixture_private.events e),'[]'::jsonb));
end $$;

-- Only Matt can look up the recipient of the email shortcut.
create or replace function public.fixture_recipient()
returns text language sql security definer set search_path = '' as $$
  select u.email from auth.users u join fixture_private.members m on m.id=u.id
  where m.name='Rusty' and exists (
    select 1 from fixture_private.members where id=auth.uid() and name='Matt'
  )
$$;

create or replace function public.fixture_post(p_topic text, p_action text, p_body text, p_revision bigint)
returns void language plpgsql security definer set search_path = '' as $$
declare actor text; prior fixture_private.events%rowtype;
begin
  select name into actor from fixture_private.members where id=auth.uid();
  if actor is null then raise exception 'Access denied' using errcode='42501'; end if;
  perform pg_advisory_xact_lock(hashtext('fixture:' || p_topic));
  select * into prior from fixture_private.events
    where topic=p_topic and action <> 'comment' order by id desc limit 1;
  if p_action <> 'comment' and p_revision is distinct from coalesce(prior.id,0) then
    raise exception 'Decision changed. Refresh and review it again.';
  end if;
  if p_action in ('comment','propose','reopen','implement','validate') and
     coalesce(p_body,'') !~ '[^[:space:]]' then raise exception 'Please add a note.'; end if;
  if not coalesce(
       p_action='comment'
    or (p_action='propose' and (prior.id is null or prior.action in ('reopen','propose')))
    or (p_action='agree' and prior.action='propose' and prior.author<>actor)
    or (p_action='reopen' and prior.id is not null and prior.action<>'reopen')
    or (p_action='implement' and actor='Matt' and prior.action='agree')
    or (p_action='validate' and actor='Matt' and prior.action='implement')
    ,false) then raise exception 'Action unavailable'; end if;
  insert into fixture_private.events(topic,author,action,body)
  values(p_topic,actor,p_action,case when p_action='agree' then prior.body else btrim(p_body) end);
end $$;

revoke all on function public.fixture_post(text,text,text,bigint), public.fixture_board(), public.fixture_recipient() from public, anon;
grant execute on function public.fixture_post(text,text,text,bigint), public.fixture_board(), public.fixture_recipient() to authenticated;
commit;
