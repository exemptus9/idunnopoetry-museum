/** Local-only, non-authoritative focus workflow over the approved public snapshot. */
import {hasWorkingDefinition} from './model.js';

const STORAGE_KEY = 'lexical-observatory.focus.v1';
const DAY_MS = 86400000;
const today = (date = new Date()) => {
  const d = new Date(date);
  return [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-');
};
const safeRead = storage => {
  try {
    const value = JSON.parse(storage?.getItem(STORAGE_KEY) || '{}');
    return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
  } catch { return {}; }
};
const safeWrite = (storage, value) => {
  try { storage?.setItem(STORAGE_KEY, JSON.stringify(value)); return Boolean(storage); }
  catch { return false; }
};
export function focusQueue(terms, mode = 'all') {
  const rows = terms.filter(term => {
    const flags = term.review?.flags || [];
    if (mode === 'definitions') return !hasWorkingDefinition(term);
    if (mode === 'sources') return flags.includes('source_needed');
    if (mode === 'authorship') return flags.includes('attribution_review') || /undetermined|unknown|uncertain/i.test(term.authorship || '');
    if (mode === 'inferred') return term.definitionStatus === 'inferred_definition' || term.review?.definitionBasis === 'inferred' || flags.includes('meaning_inferred');
    return !hasWorkingDefinition(term) || flags.some(flag => ['source_needed','attribution_review','definition_conflict','author_decision'].includes(flag)) || term.definitionStatus === 'inferred_definition';
  });
  return rows.slice().sort((a,b) => {
    const score = term => (hasWorkingDefinition(term) ? 0 : 4) + (term.review?.flags?.includes('source_needed') ? 2 : 0) + (term.review?.flags?.includes('attribution_review') ? 2 : 0) + (term.definitionStatus === 'inferred_definition' ? 1 : 0);
    return score(b)-score(a) || a.headword.localeCompare(b.headword);
  });
}
export function focusProgress(state, date = new Date()) {
  const completed = Array.isArray(state.completed) ? state.completed : [];
  const deferred = Array.isArray(state.deferred) ? state.deferred : [];
  const day = today(date);
  const days = [...new Set(completed.map(item => item.date).filter(Boolean))].sort();
  let streak = 0, cursor = new Date(date.getFullYear(),date.getMonth(),date.getDate());
  while (days.includes(today(cursor))) { streak++; cursor = new Date(cursor.getTime()-DAY_MS); }
  return {completedToday:completed.filter(item=>item.date===day).length,totalCompleted:completed.length,totalDeferred:deferred.length,streak,lastActive:days.at(-1)||null};
}
export function recordFocusDecision(state, termId, decision, date = new Date()) {
  if (!termId || !['completed','deferred'].includes(decision)) throw new Error('Choose a valid entry and focus decision.');
  const next = {completed:Array.isArray(state.completed)?state.completed.slice():[],deferred:Array.isArray(state.deferred)?state.deferred.slice():[]};
  const target = next[decision];
  if (target.some(item=>item.id===termId && item.date===today(date))) return next;
  target.push({id:termId,date:today(date)});
  return next;
}
function availableStorage() { try { return globalThis.localStorage; } catch { return null; } }
export function mountFocusMode(container, catalog, storage = availableStorage(), clock = () => new Date()) {
  let state = safeRead(storage), mode = 'all', cursor = 0, showEvidence = false;
  const persist = () => { const ok=safeWrite(storage,state); const note=container.querySelector('#focus-storage-note'); if(note)note.textContent=ok?'Progress is saved on this device only.':'Local storage is unavailable; progress will not persist after this page closes.'; };
  const render = () => {
    const rows=focusQueue(catalog.terms,mode), progress=focusProgress(state,clock());
    const remaining=rows.filter(term=>!state.completed?.some(item=>item.id===term.id)).filter(term=>!state.deferred?.some(item=>item.id===term.id && item.date===today(clock())));
    const term=remaining[Math.min(cursor,Math.max(0,remaining.length-1))];
    container.innerHTML=`<section class="section page-intro focus-intro"><p class="eyebrow">A quieter way through the lexicon</p><h1>One word.<br><em>One considered decision.</em></h1><p>Work through one public entry at a time. This is a personal review aid, not an editorial write surface. Your choices never change the public catalog.</p></section>
      <section class="section focus-workbench">
      <div class="focus-toolbar"><label>Research queue<select id="focus-mode"><option value="all">All open research</option><option value="definitions">Needs a definition</option><option value="sources">Needs a source</option><option value="authorship">Authorship questions</option><option value="inferred">Inferred meanings</option></select></label><p id="focus-storage-note" role="status"></p></div>
      <div class="focus-stats" aria-label="Personal progress"><div><strong>${progress.completedToday}</strong><span>Reviewed today</span></div><div><strong>${progress.totalCompleted}</strong><span>Total reviewed</span></div><div><strong>${progress.streak}</strong><span>Active-day streak</span></div><div><strong>${remaining.length}</strong><span>Remaining now</span></div></div>
      ${term?`<article class="focus-card" aria-live="polite"><div class="focus-card-meta"><span>${rows.indexOf(term)+1} of ${rows.length} in this queue</span><span>${term.stage==='canon'?'Canon · individual review only':term.stage}</span></div><p class="eyebrow">${(term.review?.flags||[]).map(flag=>flag.replaceAll('_',' ')).join(' · ')||'Open exploration'}</p><h2>${escapeHtml(term.headword)}</h2><p class="focus-definition">${escapeHtml(term.definition||'No developed definition is recorded yet.')}</p><div class="focus-tags">${(term.domains||[]).slice(0,4).map(tag=>'<span>'+escapeHtml(tag)+'</span>').join('')}</div>
      <button type="button" class="text-button" id="focus-evidence-toggle" aria-expanded="${showEvidence}">${showEvidence?'Hide':'Inspect'} available evidence</button>
      ${showEvidence?`<div class="focus-evidence"><p><strong>Authorship:</strong> ${escapeHtml(term.authorship||'Undetermined')}</p><p><strong>Definition status:</strong> ${escapeHtml(term.definitionStatus||'Not recorded')}</p><p><strong>Evidence basis:</strong> ${escapeHtml(term.review?.definitionBasis||'unknown')}</p><p><strong>Review note:</strong> ${escapeHtml(term.review?.note||'No public review note.')}</p><p><strong>Public witnesses:</strong> ${(term.witnesses||[]).length} · <strong>Corpus references:</strong> ${(term.corpus||[]).length}</p></div>`:''}
      <div class="focus-actions"><button type="button" class="button" id="focus-complete">Mark reviewed</button><button type="button" class="button secondary" id="focus-defer">Return later</button><button type="button" class="text-button" id="focus-open">Open full entry ↗</button></div><p class="small-meta">“Reviewed” means you inspected this item in Focus Mode. It does not mean verified, resolved, accepted, or published.</p></article>`: `<div class="focus-empty"><h2>Nothing left in this queue for now.</h2><p>You have reached the end of the currently matching public research items. Change queue or return after the next corpus refresh.</p></div>`}
      <div class="focus-footer"><button type="button" class="text-button" id="focus-reset">Reset my local progress</button><p>Progress is private to this browser profile. Clearing it does not affect lexical records.</p></div></section>`;
    container.querySelector('#focus-mode').value=mode;
    container.querySelector('#focus-mode').addEventListener('change',e=>{mode=e.target.value;cursor=0;showEvidence=false;render();});
    container.querySelector('#focus-evidence-toggle')?.addEventListener('click',()=>{showEvidence=!showEvidence;render();});
    container.querySelector('#focus-complete')?.addEventListener('click',()=>{state=recordFocusDecision(state,term.id,'completed',clock());persist();showEvidence=false;render();});
    container.querySelector('#focus-defer')?.addEventListener('click',()=>{state=recordFocusDecision(state,term.id,'deferred',clock());persist();showEvidence=false;render();});
    container.querySelector('#focus-open')?.addEventListener('click',()=>{location.href='?term='+encodeURIComponent(term.slug);});
    container.querySelector('#focus-reset')?.addEventListener('click',()=>{if(globalThis.confirm?.('Clear only this browser’s personal Focus Mode progress?')){state={completed:[],deferred:[]};persist();render();}});
    const note=container.querySelector('#focus-storage-note');if(note)note.textContent=storage?'Progress is saved on this device only.':'Local storage is unavailable; progress will not persist after this page closes.';
  };
  render();
}
function escapeHtml(value) { return String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
