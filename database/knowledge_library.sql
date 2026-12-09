-- JARVIS Ultimate: Verified Knowledge Library foundation
-- Run this once in the JARVIS Supabase project's SQL Editor.
-- This migration creates storage only; it does not start autonomous web research.

create table if not exists public.jarvis_knowledge_sources (
    id uuid primary key default gen_random_uuid(),
    canonical_url text not null,
    title text,
    publisher text,
    published_at date,
    retrieved_at timestamptz not null default now(),
    source_type text not null default 'web'
        check (source_type in ('web','document','book','dataset','other')),
    reliability_score numeric(4,3)
        check (reliability_score is null or reliability_score between 0 and 1),
    verification_status text not null default 'unverified'
        check (verification_status in ('unverified','pending','verified','disputed','rejected')),
    notes text,
    created_by uuid not null default auth.uid() references auth.users(id),
    created_at timestamptz not null default now(),
    unique (canonical_url)
);

create table if not exists public.jarvis_knowledge_items (
    id uuid primary key default gen_random_uuid(),
    category text not null,
    topic text not null,
    title text not null,
    content text not null,
    summary text,
    knowledge_type text not null default 'general'
        check (knowledge_type in ('established_science','traditional_belief','speculation','opinion','general')),
    confidence_score numeric(4,3)
        check (confidence_score is null or confidence_score between 0 and 1),
    verification_status text not null default 'pending'
        check (verification_status in ('pending','verified','disputed','rejected')),
    uncertainty_notes text,
    source_ids uuid[] not null default '{}',
    version integer not null default 1 check (version > 0),
    supersedes_id uuid references public.jarvis_knowledge_items(id),
    created_by uuid not null default auth.uid() references auth.users(id),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.jarvis_learning_runs (
    id uuid primary key default gen_random_uuid(),
    topic text not null,
    status text not null default 'queued'
        check (status in ('queued','researching','verifying','completed','failed','cancelled')),
    started_at timestamptz,
    finished_at timestamptz,
    sources_found integer not null default 0 check (sources_found >= 0),
    items_saved integer not null default 0 check (items_saved >= 0),
    error_summary text,
    created_by uuid not null default auth.uid() references auth.users(id),
    created_at timestamptz not null default now()
);

create index if not exists jarvis_knowledge_items_category_topic_idx
    on public.jarvis_knowledge_items (category, topic);
create index if not exists jarvis_knowledge_items_status_idx
    on public.jarvis_knowledge_items (verification_status, created_at desc);
create index if not exists jarvis_knowledge_sources_status_idx
    on public.jarvis_knowledge_sources (verification_status, retrieved_at desc);
create index if not exists jarvis_learning_runs_created_idx
    on public.jarvis_learning_runs (created_at desc);

alter table public.jarvis_knowledge_sources enable row level security;
alter table public.jarvis_knowledge_items enable row level security;
alter table public.jarvis_learning_runs enable row level security;

revoke all on public.jarvis_knowledge_sources from anon, authenticated;
revoke all on public.jarvis_knowledge_items from anon, authenticated;
revoke all on public.jarvis_learning_runs from anon, authenticated;

grant select, insert, update, delete on public.jarvis_knowledge_sources to authenticated;
grant select, insert, update, delete on public.jarvis_knowledge_items to authenticated;
grant select, insert, update, delete on public.jarvis_learning_runs to authenticated;

drop policy if exists "jarvis owner manages knowledge sources" on public.jarvis_knowledge_sources;
create policy "jarvis owner manages knowledge sources"
on public.jarvis_knowledge_sources
for all to authenticated
using (public.is_jarvis_owner())
with check (public.is_jarvis_owner());

drop policy if exists "jarvis owner manages knowledge items" on public.jarvis_knowledge_items;
create policy "jarvis owner manages knowledge items"
on public.jarvis_knowledge_items
for all to authenticated
using (public.is_jarvis_owner())
with check (public.is_jarvis_owner());

drop policy if exists "jarvis owner manages learning runs" on public.jarvis_learning_runs;
create policy "jarvis owner manages learning runs"
on public.jarvis_learning_runs
for all to authenticated
using (public.is_jarvis_owner())
with check (public.is_jarvis_owner());

comment on table public.jarvis_knowledge_sources is
'Verified Knowledge Library source metadata; source reliability and verification are explicit.';
comment on table public.jarvis_knowledge_items is
'Knowledge records distinguish established science, traditional belief, speculation, opinion, and general information.';
comment on table public.jarvis_learning_runs is
'Audit log for owner-authorized knowledge research runs.';
