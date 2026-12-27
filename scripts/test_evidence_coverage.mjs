import test from 'node:test';
import assert from 'node:assert/strict';
import {evidenceCoverage} from '../museum-static/observatory/evidence.js';
const rows=[
 {headword:'A',definition:'Meaning',definitionStatus:'working_definition',witnesses:[{id:'w'}],corpus:[],earliestAppearance:'2026-01-01',provenanceSummary:'Summary',authorship:'Author reported',review:{flags:[]}},
 {headword:'B',definition:'',definitionStatus:'awaiting_definition',witnesses:[],corpus:[{id:'c'}],authorship:'Origin undetermined',review:{flags:['source_needed']}},
 {headword:'C',definition:'Maybe',definitionStatus:'inferred_definition',witnesses:[],corpus:[],authorship:'unknown',review:{definitionBasis:'inferred',flags:[]}}
];
test('coverage metrics count public projection indicators independently without conflating evidence classes',()=>{
 assert.deepEqual(evidenceCoverage(rows),{total:3,withDefinition:2,withoutDefinition:1,inferredDefinition:1,withPublicWitnesses:1,withCorpusReferences:1,withAnyPublicSource:2,withEarliestAppearance:1,withProvenanceSummary:1,authorshipUndetermined:2,sourceReviewNeeded:1,noPublicSourceReference:1});
});
test('empty catalog returns zero counts without division or fabricated completeness',()=>{assert.equal(evidenceCoverage([]).total,0);assert.equal(evidenceCoverage([]).noPublicSourceReference,0);});
