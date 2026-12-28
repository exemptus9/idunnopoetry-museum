import test from 'node:test';
import assert from 'node:assert/strict';
import {focusQueue,focusProgress,recordFocusDecision} from '../museum-static/observatory/focus.js';
const term=(id,extra={})=>({id,headword:id,stage:'forge',definition:'',definitionStatus:'awaiting_definition',authorship:'Origin undetermined',review:{flags:[],definitionBasis:'unknown'},...extra});
test('queues are specific, deterministic and never include Canon as an editable workflow',()=>{
 const rows=[term('definition'),term('source',{definition:'Meaning',definitionStatus:'working_definition',review:{flags:['source_needed'],definitionBasis:'unknown'}}),term('canon',{stage:'canon'}),term('inferred',{definition:'Maybe',definitionStatus:'inferred_definition'})];
 assert.deepEqual(focusQueue(rows,'definitions').map(x=>x.id),['canon','definition']);
 assert.deepEqual(focusQueue(rows,'sources').map(x=>x.id),['source']);
 assert.deepEqual(focusQueue(rows,'inferred').map(x=>x.id),['inferred']);
});
test('progress counts reviewed records and computes consecutive local calendar days',()=>{
 const state={completed:[{id:'a',date:'2026-12-25'},{id:'b',date:'2026-12-26'}],deferred:[{id:'c',date:'2026-12-26'}]};
 assert.deepEqual(focusProgress(state,new Date(2026,11,26)),{completedToday:1,totalCompleted:2,totalDeferred:1,streak:2,lastActive:'2026-12-26'});
});
test('decisions are idempotent per entry per day and preserve previous progress',()=>{
 const date=new Date(2026,11,26),state=recordFocusDecision({},'a','completed',date),again=recordFocusDecision(state,'a','completed',date);
 assert.deepEqual(again.completed,[{id:'a',date:'2026-12-26'}]);
 const deferred=recordFocusDecision(again,'b','deferred',date);assert.equal(deferred.completed.length,1);assert.equal(deferred.deferred.length,1);
 assert.throws(()=>recordFocusDecision(state,'','completed',date),/valid entry/);
});
