-- Owner-scoped metadata updates; source transcript versions remain append-only.
create or replace function public.origin_story_update(p_story_id uuid,p_title text,p_subject text,p_notes_private text,p_duration_ms bigint default null)
returns boolean language plpgsql security invoker set search_path='' as $$
begin
 update private.origin_stories set title=coalesce(p_title,''),subject=coalesce(p_subject,''),notes_private=coalesce(p_notes_private,''),recording_duration_ms=p_duration_ms,updated_at=now()
 where id=p_story_id and owner_id=(select auth.uid());
 if not found then raise exception 'Story not found or access denied'; end if;
 return true;
end $$;
revoke all on function public.origin_story_update(uuid,text,text,text,bigint) from public,anon;
grant execute on function public.origin_story_update(uuid,text,text,text,bigint) to authenticated;
