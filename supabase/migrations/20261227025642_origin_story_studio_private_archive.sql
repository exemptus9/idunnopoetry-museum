-- Origin Story Studio: private, owner-scoped oral-history archive.
-- Applied to Supabase project csqhnfoxyioazxyvhufu as migration
-- 20261227025642_origin_story_studio_private_archive.
-- This source file mirrors the applied schema. No transcript/audio content is seeded.

create schema if not exists private;
revoke all on schema private from public, anon;
grant usage on schema private to authenticated;

create table private.origin_story_owners (
 user_id uuid primary key references auth.users(id) on delete cascade,
 role text not null default 'owner' check (role in ('owner','editor')),
 granted_at timestamptz not null default now()
);
alter table private.origin_story_owners enable row level security;
create policy origin_story_owners_read_self on private.origin_story_owners
 for select to authenticated using (user_id=(select auth.uid()));
grant select on private.origin_story_owners to authenticated;
insert into private.origin_story_owners(user_id,role)
select id,'owner' from auth.users
where id='9435e3ab-05a1-43b7-ba64-3626152e34ec'::uuid
on conflict(user_id) do nothing;

create table private.origin_stories (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null references auth.users(id) on delete cascade,
 title text not null default '' check(char_length(title)<=180),
 subject text not null default '' check(char_length(subject)<=180),
 notes_private text not null default '' check(char_length(notes_private)<=10000),
 status text not null default 'draft' check(status in ('draft','recording','transcribing','transcript_review','analysis_ready','editorial_review','approved_private','approved_public','archived')),
 visibility text not null default 'private' check(visibility in ('private','approved_public')),
 source_capture_method text not null default 'browser_recording' check(source_capture_method in ('browser_recording','uploaded_audio','typed_narration')),
 language text, recording_duration_ms bigint check(recording_duration_ms is null or recording_duration_ms>=0),
 current_transcript_version_id uuid,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(), archived_at timestamptz
);
create table private.origin_audio_assets (
 id uuid primary key default gen_random_uuid(),
 story_id uuid not null references private.origin_stories(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 object_path text not null unique, mime_type text not null,
 byte_size bigint not null check(byte_size>0 and byte_size<=262144000),
 duration_ms bigint check(duration_ms is null or duration_ms>=0),
 checksum_sha256 text check(checksum_sha256 is null or checksum_sha256~'^[0-9a-f]{64}$'),
 consent_state text not null default 'author_confirmed' check(consent_state in ('author_confirmed','pending','revoked')),
 retention_state text not null default 'active' check(retention_state in ('active','delete_requested','deleted')),
 created_at timestamptz not null default now(), deleted_at timestamptz
);
create table private.origin_transcript_versions (
 id uuid primary key default gen_random_uuid(),
 story_id uuid not null references private.origin_stories(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 version_number integer not null check(version_number>0),
 transcript_text text not null check(char_length(transcript_text) between 1 and 500000),
 transcript_kind text not null check(transcript_kind in ('machine_raw','author_corrected','author_original')),
 transcription_provider text, model text, language text,
 confidence_metadata jsonb not null default '{}'::jsonb check(jsonb_typeof(confidence_metadata)='object'),
 source_audio_asset_id uuid references private.origin_audio_assets(id) on delete set null,
 supersedes_version_id uuid references private.origin_transcript_versions(id) on delete set null,
 created_at timestamptz not null default now(), unique(story_id,version_number)
);
alter table private.origin_stories add constraint origin_stories_current_transcript_fk
 foreign key(current_transcript_version_id) references private.origin_transcript_versions(id) on delete set null;

create table private.origin_story_analyses (
 id uuid primary key default gen_random_uuid(),
 story_id uuid not null references private.origin_stories(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 source_transcript_version_id uuid not null references private.origin_transcript_versions(id) on delete restrict,
 analysis_kind text not null check(analysis_kind in ('origin_capsule','short_summary','narrative_summary','timeline','formation_analysis','semantic_history','entities_and_links','open_questions','complete')),
 content jsonb not null check(jsonb_typeof(content) in ('object','array','string')),
 model text, prompt_version text not null default 'origin-story-v1',
 status text not null default 'proposed' check(status in ('proposed','accepted','rejected','superseded')),
 accepted_by uuid references auth.users(id) on delete set null, accepted_at timestamptz,
 uncertainty_notes text not null default '', created_at timestamptz not null default now()
);
create table private.origin_story_links (
 id uuid primary key default gen_random_uuid(),
 story_id uuid not null references private.origin_stories(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 target_type text not null check(target_type in ('lexical_entry','definition_version','poem','conversation_witness','archive_record','external_publication','project')),
 target_id text not null check(char_length(target_id) between 1 and 500),
 relationship_type text not null check(relationship_type in ('originates','explains','revises','mentions','inspired_by','corroborates','conflicts_with','related_to')),
 evidence_excerpt text not null default '' check(char_length(evidence_excerpt)<=5000),
 status text not null default 'proposed' check(status in ('proposed','confirmed','rejected')),
 created_at timestamptz not null default now(), reviewed_at timestamptz
);
create table private.origin_story_events (
 id bigint generated always as identity primary key,
 story_id uuid not null references private.origin_stories(id) on delete cascade,
 owner_id uuid not null references auth.users(id) on delete cascade,
 actor_id uuid not null references auth.users(id) on delete restrict,
 event_type text not null check(event_type in ('story_created','recording_registered','transcript_created','transcript_corrected','analysis_generated','analysis_accepted','analysis_rejected','evidence_linked','visibility_changed','audio_delete_requested','story_archived')),
 target_id uuid, detail jsonb not null default '{}'::jsonb check(jsonb_typeof(detail)='object'),
 recorded_at timestamptz not null default now()
);

create index origin_stories_owner_updated_idx on private.origin_stories(owner_id,updated_at desc);
create index origin_audio_story_idx on private.origin_audio_assets(story_id,created_at desc);
create index origin_transcript_story_idx on private.origin_transcript_versions(story_id,version_number desc);
create index origin_analysis_story_idx on private.origin_story_analyses(story_id,created_at desc);
create index origin_links_story_idx on private.origin_story_links(story_id,created_at desc);
create index origin_events_story_idx on private.origin_story_events(story_id,recorded_at desc);
create index origin_events_owner_idx on private.origin_story_events(owner_id,recorded_at desc);

alter table private.origin_stories enable row level security;
alter table private.origin_audio_assets enable row level security;
alter table private.origin_transcript_versions enable row level security;
alter table private.origin_story_analyses enable row level security;
alter table private.origin_story_links enable row level security;
alter table private.origin_story_events enable row level security;

create policy origin_stories_owner_select on private.origin_stories for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_stories_owner_insert on private.origin_stories for insert to authenticated
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_stories_owner_update on private.origin_stories for update to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())))
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));

create policy origin_audio_owner_select on private.origin_audio_assets for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_audio_owner_insert on private.origin_audio_assets for insert to authenticated
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_stories s where s.id=story_id and s.owner_id=(select auth.uid())));
create policy origin_audio_owner_update on private.origin_audio_assets for update to authenticated
 using(owner_id=(select auth.uid())) with check(owner_id=(select auth.uid()));

create policy origin_transcripts_owner_select on private.origin_transcript_versions for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_transcripts_owner_insert on private.origin_transcript_versions for insert to authenticated
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_stories s where s.id=story_id and s.owner_id=(select auth.uid())));

create policy origin_analyses_owner_select on private.origin_story_analyses for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_analyses_owner_insert on private.origin_story_analyses for insert to authenticated
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_stories s where s.id=story_id and s.owner_id=(select auth.uid())));
create policy origin_analyses_owner_update on private.origin_story_analyses for update to authenticated
 using(owner_id=(select auth.uid())) with check(owner_id=(select auth.uid()));

create policy origin_links_owner_select on private.origin_story_links for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_links_owner_insert on private.origin_story_links for insert to authenticated
 with check(owner_id=(select auth.uid()) and exists(select 1 from private.origin_stories s where s.id=story_id and s.owner_id=(select auth.uid())));
create policy origin_links_owner_update on private.origin_story_links for update to authenticated
 using(owner_id=(select auth.uid())) with check(owner_id=(select auth.uid()));

create policy origin_events_owner_select on private.origin_story_events for select to authenticated
 using(owner_id=(select auth.uid()) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_events_owner_insert on private.origin_story_events for insert to authenticated
 with check(owner_id=(select auth.uid()) and actor_id=(select auth.uid()) and exists(select 1 from private.origin_stories s where s.id=story_id and s.owner_id=(select auth.uid())));

grant select,insert,update on private.origin_stories to authenticated;
grant select,insert,update on private.origin_audio_assets to authenticated;
grant select,insert on private.origin_transcript_versions to authenticated;
grant select,insert,update on private.origin_story_analyses to authenticated;
grant select,insert,update on private.origin_story_links to authenticated;
grant select,insert on private.origin_story_events to authenticated;
grant usage,select on all sequences in schema private to authenticated;

insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values('origin-story-audio','origin-story-audio',false,262144000,array['audio/webm','audio/mp4','audio/ogg','audio/wav','audio/mpeg','audio/aac','audio/x-m4a'])
on conflict(id) do update set public=false,file_size_limit=excluded.file_size_limit,allowed_mime_types=excluded.allowed_mime_types;
create policy origin_story_audio_read_own on storage.objects for select to authenticated
 using(bucket_id='origin-story-audio' and (storage.foldername(name))[1]=(select auth.uid()::text) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_story_audio_upload_own on storage.objects for insert to authenticated
 with check(bucket_id='origin-story-audio' and (storage.foldername(name))[1]=(select auth.uid()::text) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));
create policy origin_story_audio_delete_own on storage.objects for delete to authenticated
 using(bucket_id='origin-story-audio' and (storage.foldername(name))[1]=(select auth.uid()::text) and exists(select 1 from private.origin_story_owners o where o.user_id=(select auth.uid())));

create or replace function public.origin_story_create(p_title text default '',p_subject text default '',p_notes_private text default '',p_capture_method text default 'browser_recording')
returns uuid language plpgsql security invoker set search_path='' as $$
declare v_id uuid;
begin
 if (select auth.uid()) is null then raise exception 'Authentication required'; end if;
 insert into private.origin_stories(owner_id,title,subject,notes_private,source_capture_method)
 values((select auth.uid()),coalesce(p_title,''),coalesce(p_subject,''),coalesce(p_notes_private,''),coalesce(p_capture_method,'browser_recording')) returning id into v_id;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type) values(v_id,(select auth.uid()),(select auth.uid()),'story_created');
 return v_id;
end $$;
create or replace function public.origin_story_list()
returns table(id uuid,title text,subject text,status text,created_at timestamptz,updated_at timestamptz)
language sql security invoker set search_path='' as $$
 select s.id,s.title,s.subject,s.status,s.created_at,s.updated_at from private.origin_stories s
 where s.owner_id=(select auth.uid()) order by s.updated_at desc
$$;
create or replace function public.origin_story_get(p_story_id uuid)
returns jsonb language sql security invoker set search_path='' as $$
 select jsonb_build_object('story',to_jsonb(s),
 'audio',coalesce((select jsonb_agg(to_jsonb(a) order by a.created_at desc) from private.origin_audio_assets a where a.story_id=s.id),'[]'::jsonb),
 'transcripts',coalesce((select jsonb_agg(to_jsonb(t) order by t.version_number) from private.origin_transcript_versions t where t.story_id=s.id),'[]'::jsonb),
 'analyses',coalesce((select jsonb_agg(to_jsonb(a) order by a.created_at desc) from private.origin_story_analyses a where a.story_id=s.id),'[]'::jsonb),
 'links',coalesce((select jsonb_agg(to_jsonb(l) order by l.created_at desc) from private.origin_story_links l where l.story_id=s.id),'[]'::jsonb),
 'events',coalesce((select jsonb_agg(to_jsonb(e) order by e.recorded_at desc) from private.origin_story_events e where e.story_id=s.id),'[]'::jsonb))
 from private.origin_stories s where s.id=p_story_id and s.owner_id=(select auth.uid())
$$;
create or replace function public.origin_story_save_transcript(p_story_id uuid,p_text text,p_kind text,p_provider text default null,p_model text default null,p_language text default null,p_confidence_metadata jsonb default '{}'::jsonb,p_source_audio_asset_id uuid default null,p_supersedes_version_id uuid default null)
returns uuid language plpgsql security invoker set search_path='' as $$
declare v_version integer; v_id uuid;
begin
 perform 1 from private.origin_stories s where s.id=p_story_id and s.owner_id=(select auth.uid()) for update;
 if not found then raise exception 'Story not found or access denied'; end if;
 select coalesce(max(t.version_number),0)+1 into v_version from private.origin_transcript_versions t where t.story_id=p_story_id;
 insert into private.origin_transcript_versions(story_id,owner_id,version_number,transcript_text,transcript_kind,transcription_provider,model,language,confidence_metadata,source_audio_asset_id,supersedes_version_id)
 values(p_story_id,(select auth.uid()),v_version,p_text,p_kind,p_provider,p_model,p_language,coalesce(p_confidence_metadata,'{}'::jsonb),p_source_audio_asset_id,p_supersedes_version_id) returning id into v_id;
 update private.origin_stories set current_transcript_version_id=v_id,status='transcript_review',updated_at=now() where id=p_story_id;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type,target_id,detail)
 values(p_story_id,(select auth.uid()),(select auth.uid()),case when p_kind='machine_raw' then 'transcript_created' else 'transcript_corrected' end,v_id,jsonb_build_object('version',v_version,'kind',p_kind));
 return v_id;
end $$;
create or replace function public.origin_story_register_audio(p_story_id uuid,p_object_path text,p_mime_type text,p_byte_size bigint,p_duration_ms bigint default null,p_checksum_sha256 text default null)
returns uuid language plpgsql security invoker set search_path='' as $$
declare v_id uuid;
begin
 if (select auth.uid())::text<>split_part(p_object_path,'/',1) then raise exception 'Audio path must be scoped to the authenticated owner'; end if;
 if not exists(select 1 from private.origin_stories s where s.id=p_story_id and s.owner_id=(select auth.uid())) then raise exception 'Story not found or access denied'; end if;
 insert into private.origin_audio_assets(story_id,owner_id,object_path,mime_type,byte_size,duration_ms,checksum_sha256)
 values(p_story_id,(select auth.uid()),p_object_path,p_mime_type,p_byte_size,p_duration_ms,p_checksum_sha256) returning id into v_id;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type,target_id,detail)
 values(p_story_id,(select auth.uid()),(select auth.uid()),'recording_registered',v_id,jsonb_build_object('mime_type',p_mime_type,'byte_size',p_byte_size,'duration_ms',p_duration_ms));
 return v_id;
end $$;
create or replace function public.origin_story_save_analysis(p_story_id uuid,p_transcript_version_id uuid,p_kind text,p_content jsonb,p_model text default null,p_prompt_version text default 'origin-story-v1',p_uncertainty_notes text default '')
returns uuid language plpgsql security invoker set search_path='' as $$
declare v_id uuid;
begin
 if not exists(select 1 from private.origin_transcript_versions t where t.id=p_transcript_version_id and t.story_id=p_story_id and t.owner_id=(select auth.uid())) then raise exception 'Selected transcript version not found or access denied'; end if;
 insert into private.origin_story_analyses(story_id,owner_id,source_transcript_version_id,analysis_kind,content,model,prompt_version,uncertainty_notes)
 values(p_story_id,(select auth.uid()),p_transcript_version_id,p_kind,p_content,p_model,coalesce(p_prompt_version,'origin-story-v1'),coalesce(p_uncertainty_notes,'')) returning id into v_id;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type,target_id,detail)
 values(p_story_id,(select auth.uid()),(select auth.uid()),'analysis_generated',v_id,jsonb_build_object('kind',p_kind,'transcript_version_id',p_transcript_version_id));
 update private.origin_stories set status='editorial_review',updated_at=now() where id=p_story_id and owner_id=(select auth.uid());
 return v_id;
end $$;
create or replace function public.origin_story_review_analysis(p_analysis_id uuid,p_decision text)
returns boolean language plpgsql security invoker set search_path='' as $$
declare v_story uuid;
begin
 if p_decision not in ('accepted','rejected') then raise exception 'Decision must be accepted or rejected'; end if;
 update private.origin_story_analyses set status=p_decision,accepted_by=case when p_decision='accepted' then (select auth.uid()) else null end,accepted_at=case when p_decision='accepted' then now() else null end
 where id=p_analysis_id and owner_id=(select auth.uid()) returning story_id into v_story;
 if not found then raise exception 'Analysis not found or access denied'; end if;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type,target_id,detail)
 values(v_story,(select auth.uid()),(select auth.uid()),case when p_decision='accepted' then 'analysis_accepted' else 'analysis_rejected' end,p_analysis_id,jsonb_build_object('decision',p_decision));
 return true;
end $$;
create or replace function public.origin_story_link_evidence(p_story_id uuid,p_target_type text,p_target_id text,p_relationship_type text,p_evidence_excerpt text default '')
returns uuid language plpgsql security invoker set search_path='' as $$
declare v_id uuid;
begin
 insert into private.origin_story_links(story_id,owner_id,target_type,target_id,relationship_type,evidence_excerpt)
 values(p_story_id,(select auth.uid()),p_target_type,p_target_id,p_relationship_type,coalesce(p_evidence_excerpt,'')) returning id into v_id;
 insert into private.origin_story_events(story_id,owner_id,actor_id,event_type,target_id,detail)
 values(p_story_id,(select auth.uid()),(select auth.uid()),'evidence_linked',v_id,jsonb_build_object('target_type',p_target_type,'target_id',p_target_id,'relationship_type',p_relationship_type));
 return v_id;
end $$;

revoke all on function public.origin_story_create(text,text,text,text) from public,anon;
revoke all on function public.origin_story_list() from public,anon;
revoke all on function public.origin_story_get(uuid) from public,anon;
revoke all on function public.origin_story_save_transcript(uuid,text,text,text,text,text,jsonb,uuid,uuid) from public,anon;
revoke all on function public.origin_story_register_audio(uuid,text,text,bigint,bigint,text) from public,anon;
revoke all on function public.origin_story_save_analysis(uuid,uuid,text,jsonb,text,text,text) from public,anon;
revoke all on function public.origin_story_review_analysis(uuid,text) from public,anon;
revoke all on function public.origin_story_link_evidence(uuid,text,text,text,text) from public,anon;
grant execute on function public.origin_story_create(text,text,text,text) to authenticated;
grant execute on function public.origin_story_list() to authenticated;
grant execute on function public.origin_story_get(uuid) to authenticated;
grant execute on function public.origin_story_save_transcript(uuid,text,text,text,text,text,jsonb,uuid,uuid) to authenticated;
grant execute on function public.origin_story_register_audio(uuid,text,text,bigint,bigint,text) to authenticated;
grant execute on function public.origin_story_save_analysis(uuid,uuid,text,jsonb,text,text,text) to authenticated;
grant execute on function public.origin_story_review_analysis(uuid,text) to authenticated;
grant execute on function public.origin_story_link_evidence(uuid,text,text,text,text) to authenticated;
