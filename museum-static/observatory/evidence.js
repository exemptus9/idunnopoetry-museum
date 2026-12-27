/** Descriptive coverage metrics for the approved public projection only. */
import {hasWorkingDefinition} from './model.js';
export function evidenceCoverage(terms) {
 const rows=Array.isArray(terms)?terms:[];
 const count=fn=>rows.filter(fn).length;
 return {
  total:rows.length,
  withDefinition:count(hasWorkingDefinition),
  withoutDefinition:count(t=>!hasWorkingDefinition(t)),
  inferredDefinition:count(t=>t.definitionStatus==='inferred_definition'||t.review?.definitionBasis==='inferred'),
  withPublicWitnesses:count(t=>(t.witnesses||[]).length>0),
  withCorpusReferences:count(t=>(t.corpus||[]).length>0),
  withAnyPublicSource:count(t=>(t.witnesses||[]).length+(t.corpus||[]).length>0),
  withEarliestAppearance:count(t=>Boolean(t.earliestAppearance)),
  withProvenanceSummary:count(t=>Boolean(t.provenanceSummary)),
  authorshipUndetermined:count(t=>/undetermined|unknown|uncertain/i.test(t.authorship||'')),
  sourceReviewNeeded:count(t=>(t.review?.flags||[]).includes('source_needed')),
  noPublicSourceReference:count(t=>!(t.witnesses||[]).length&&!(t.corpus||[]).length)
 };
}
export function mountEvidenceCoverage(container,terms) {
 const m=evidenceCoverage(terms);
 const pct=n=>m.total?Math.round(n/m.total*100):0;
 const metric=(label,value,description)=>'<article class="evidence-metric"><strong>'+value+'</strong><span>'+label+'</span><small>'+description+'</small></article>';
 container.innerHTML='<section class="section page-intro"><p class="eyebrow">Research observability</p><h1>Measure what is known.<br><em>Expose what is missing.</em></h1><p>A transparent coverage view of the approved public projection. These counts describe which fields and public references are present; they do not prove source quality, originality, or completeness of the private archive.</p></section><section class="section evidence-dashboard"><div class="evidence-warning"><strong>Scope limitation</strong><p>This page can see only the public snapshot. Private conversations, notebooks, Word Archive records, and unapproved source excerpts are intentionally excluded. An empty public source field means “not present in this projection,” not “no source exists.”</p></div><h2>Definition maturity</h2><div class="evidence-grid">'+metric('Public entries',m.total,'Current loaded public snapshot')+metric('Developed definitions',m.withDefinition,pct(m.withDefinition)+'% of public entries')+metric('Awaiting definitions',m.withoutDefinition,pct(m.withoutDefinition)+'% of public entries')+metric('Inferred readings',m.inferredDefinition,'Remain provisional until author decision')+'</div><h2>Public provenance indicators</h2><div class="evidence-grid">'+metric('With any public source reference',m.withAnyPublicSource,pct(m.withAnyPublicSource)+'% of public entries')+metric('With witness records',m.withPublicWitnesses,'Witness count is not primary-source count')+metric('With corpus references',m.withCorpusReferences,'References may share an underlying source')+metric('With provenance summary',m.withProvenanceSummary,'Summary text is not a source itself')+metric('With earliest appearance date',m.withEarliestAppearance,'Date precision and claim basis still require inspection')+metric('Authorship undetermined',m.authorshipUndetermined,'Unknown is preserved, not guessed')+metric('Flagged for source review',m.sourceReviewNeeded,'Existing public review flags')+metric('No source reference in projection',m.noPublicSourceReference,'Does not establish absence elsewhere')+'</div><h2>Coverage by entry</h2><div class="evidence-table-wrap"><table class="evidence-table"><thead><tr><th>Entry</th><th>Definition</th><th>Witnesses</th><th>Corpus</th><th>Earliest appearance</th><th>Authorship</th></tr></thead><tbody>'+rows.slice().sort((a,b)=>a.headword.localeCompare(b.headword)).map(t=>'<tr><th><a href="?term='+encodeURIComponent(t.slug)+'">'+escapeHtml(t.headword)+'</a></th><td>'+escapeHtml(t.definitionStatus||'unknown')+'</td><td>'+((t.witnesses||[]).length)+'</td><td>'+((t.corpus||[]).length)+'</td><td>'+escapeHtml(t.earliestAppearance||'Not recorded')+'</td><td>'+escapeHtml(t.authorship||'Undetermined')+'</td></tr>').join('')+'</tbody></table></div><p class="small-meta">All metrics are recalculated from the catalog loaded in this browser session. No AI-generated probability or originality score is presented.</p></section>';
}
function escapeHtml(value){return String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));}
