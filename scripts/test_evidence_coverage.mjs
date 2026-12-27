import test from 'node:test';
import assert from 'node:assert/strict';
import {evidenceCoverage} from '../museum-static/observatory/evidence.js';
const rows=[
 {headword:'A',definition:'Meaning',definitionStatus:'working_definition',witnesses:[{id:'w',evidence:'verified'}],corpus:[],earliestAppearance:'2026-01-01',provenanceSummary:'Summary',authorship:'Author reported',review:{flags:[]}},
 {headword:'B',definition:'',definitionStatus:'awaiting_definition',witnesses:[],corpus:[{id:'c',evidence:'supported'}],authorship:'Origin undetermined',review:{flags:['source_needed']}},
 {headword:'C',definition:'Maybe',definitionStatus:'inferred_definition',witnesses:[{id:'w2',evidence:'hypothetical'}],corpus:[{id:'c2',evidence:'unknown'}],authorship:'unknown',review:{definitionBasis:'inferred',flags:[]}}
];
test('coverage metrics keep evidence classes and relation types separate',()=>{
 assert.deepEqual(evidenceCoverage(rows,[{inferred:false},{inferred:true}]),{total:3,withDefinition:2,withoutDefinition:1,inferredDefinition:1,withPublicWitnesses:2,withCorpusReferences:2,withAnyPublicSource:3,withMultipleReferences:1,withEarliestAppearance:1,withProvenanceSummary:1,authorshipUndetermined:2,sourceReviewNeeded:1,noPublicSourceReference:0,totalSourceReferences:4,evidenceCounts:{verified:1,supported:1,reported:0,hypothetical:1,unknown:1},documentedRelations:1,inferredRelations:1});
});
test('empty catalog returns zero counts without fabricated completeness',()=>{const m=evidenceCoverage([]);assert.equal(m.total,0);assert.equal(m.noPublicSourceReference,0);assert.equal(m.totalSourceReferences,0);});
