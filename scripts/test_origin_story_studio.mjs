import test from 'node:test';
import assert from 'node:assert/strict';
import {buildAnalysisPrompt,buildStoryPackage,buildLocalDraft,parseLocalDraft,safeStoryFilename} from '../museum-static/observatory/origin-studio.js';

test('analysis prompt preserves the exact transcript and establishes provenance boundaries',()=>{
 const transcript='I called it Lexignition—well, that was the spelling I settled on later. Maybe it began earlier.';
 const prompt=buildAnalysisPrompt({title:'A word story',subject:'Lexignition',transcript,mode:'complete'});
 assert.ok(prompt.includes(transcript));
 assert.match(prompt,/Do not invent dates/);
 assert.match(prompt,/Treat the transcript as the author’s account/);
 assert.match(prompt,/source excerpt/i);
 assert.match(prompt,/contradictions/i);
 assert.match(prompt,/Lexignition/);
});
test('analysis prompt rejects an empty transcript',()=>{
 assert.throws(()=>buildAnalysisPrompt({transcript:'  '}),/Add or dictate a transcript/);
});
test('story package preserves source and AI output as separate unapproved layers',()=>{
 const pack=buildStoryPackage({title:'My story',subject:'A word',transcript:'My exact words.',analysis:'A summary.',recordingFile:'my-story.webm',createdAt:'2026-12-27T00:00:00.000Z'});
 assert.equal(pack.source.transcript,'My exact words.');
 assert.equal(pack.source.recordingFile,'my-story.webm');
 assert.equal(pack.aiAnalysis.content,'A summary.');
 assert.equal(pack.aiAnalysis.status,'author_supplied_ai_output_unreviewed');
 assert.equal(pack.publication.approved,false);
 assert.equal(pack.publication.visibility,'private_local_export');
});
test('filename normalization is bounded and safe',()=>{
 assert.equal(safeStoryFilename('Eloexa / A Word Story'),'eloexa-a-word-story');
 assert.equal(safeStoryFilename('!!!'),'origin-story');
 assert.ok(safeStoryFilename('a'.repeat(100)).length<=64);
});

test('filename normalization removes combining marks while preserving readable words',()=>{
 assert.equal(safeStoryFilename('Cortéxual / Éloexa'),'cortexual-eloexa');
 assert.equal(safeStoryFilename('   '),'origin-story');
});
test('the complete origin prompt keeps the transcript as an explicit quoted source boundary',()=>{
 const transcript='First I called it X. No, wait: the earlier spelling was Y.';
 const prompt=buildAnalysisPrompt({transcript,mode:'timeline'});
 assert.ok(prompt.includes('<<<TRANSCRIPT\n'+transcript+'\nTRANSCRIPT>>>'));
 assert.match(prompt,/approximate|unknown/i);
 assert.match(prompt,/ANALYSIS EMPHASIS/);
});

test('browser discard waits for MediaRecorder stop before clearing the active recording',async()=>{
 const {readFileSync}=await import('node:fs');
 const source=readFileSync(new URL('../museum-static/observatory/origin-studio.js',import.meta.url),'utf8');
 assert.match(source,/discardRequested=true;\\s*recorder\\.stop\\(\\);\\s*return;/);
 assert.match(source,/if\\(discardRequested\\)\\s*\\{[\\s\\S]*?recordingBlob=null[\\s\\S]*?audio\\.removeAttribute\\('src'\\)/);
 assert.match(source,/download\\.removeAttribute\\('href'\\)/);
});

test('local draft is opt-in, versioned, and excludes microphone audio',()=>{
 const draft=buildLocalDraft({title:'Questalien',subject:'Questalien',notes:'Memory context',transcript:'My exact narration.',analysis:'AI summary, not yet reviewed.',mode:'timeline',savedAt:'2026-12-26T12:00:00.000Z'});
 assert.equal(draft.schema,'lexical-observatory.origin-story.local-draft.v1');
 assert.equal(draft.fields.transcript,'My exact narration.');
 assert.equal(draft.fields.analysis,'AI summary, not yet reviewed.');
 assert.equal(draft.fields.mode,'timeline');
 assert.equal(draft.audio.included,false);
 assert.match(draft.audio.instruction,/separate files/);
});
test('local draft parser validates schema and preserves all text fields exactly',()=>{
 const draft=buildLocalDraft({title:'  Exact title  ',transcript:'Line one\\nLine two',analysis:'Unapproved wording'});
 const parsed=parseLocalDraft(JSON.stringify(draft));
 assert.equal(parsed.fields.title,'  Exact title  ');
 assert.equal(parsed.fields.transcript,'Line one\\nLine two');
 assert.equal(parsed.fields.analysis,'Unapproved wording');
 assert.throws(()=>parseLocalDraft('{bad json'),/valid JSON/);
 assert.throws(()=>parseLocalDraft({schema:'wrong',fields:{}}),/supported Origin Story/);
});
test('local draft parser does not silently accept missing source fields',()=>{
 const draft=buildLocalDraft({transcript:'Original'});
 delete draft.fields.notes;
 assert.throws(()=>parseLocalDraft(draft),/missing a valid notes field/);
});
test('origin studio exposes explicit local save, restore and delete controls without autosaving',async()=>{
 const {readFileSync}=await import('node:fs');
 const html=readFileSync(new URL('../museum-static/observatory/origin-studio.html',import.meta.url),'utf8');
 const source=readFileSync(new URL('../museum-static/observatory/origin-studio.js',import.meta.url),'utf8');
 for(const id of ['save-local-draft','restore-local-draft','delete-local-draft']) assert.match(html,new RegExp('id="'+id+'"'));
 assert.match(source,/localStorage\\.setItem\\(localDraftKey/);
 assert.match(source,/localStorage\\.removeItem\\(localDraftKey/);
 assert.match(source,/window\\.confirm\\(/);
 assert.doesNotMatch(source,/addEventListener\\('input',[\\s\\S]{0,250}localStorage\\.setItem/);
});

test('story package explicitly records that audio is separate and AI output remains unapproved',()=>{
 const pack=buildStoryPackage({transcript:'Source',analysis:'Proposed summary',recordingFile:'story.webm'});
 assert.equal(pack.source.audioEmbedded,false);
 assert.equal(pack.source.audioHandling,'separate_download_required');
 assert.equal(pack.review.authorDecision,'pending');
 assert.equal(pack.review.aiTextAcceptedAsAuthorMeaning,false);
 assert.equal(pack.publication.approved,false);
});
test('unknown analysis mode safely falls back to complete analysis',()=>{
 const prompt=buildAnalysisPrompt({transcript:'My source.',mode:'unexpected-mode'});
 assert.match(prompt,/Return all requested summary levels/);
 const pack=buildStoryPackage({transcript:'My source.',mode:'unexpected-mode'});
 assert.equal(pack.aiAnalysis.mode,'complete');
});
