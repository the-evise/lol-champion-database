'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const records=read('data/champions.json');
const catalog=read('dist/data/catalog.json');
const index=read('dist/data/dependence-index.json');
const source=fs.readFileSync(path.join(root,'web/app.js'),'utf8');
const context=vm.createContext({URLSearchParams,location:{search:'',hash:''}});
vm.runInContext(source.slice(0,source.indexOf("document.addEventListener('click'")),context);
Object.assign(context,{testData:catalog.champions,testIndex:index,teamLabels:catalog.team_contributions,combatLabels:catalog.combat_patterns});
vm.runInContext('catalog=testData;dependenceIndex=testIndex;teamTaxonomy=teamLabels;combatTaxonomy=combatLabels;',context);
function matches(query){context.location.search=query;vm.runInContext('readState()',context);return JSON.parse(vm.runInContext('JSON.stringify(filtered().map(c=>c.id))',context));}
assert.equal(Object.keys(index).length,173);
assert.equal(fs.statSync(path.join(root,'dist/data/catalog.json')).size<100000,true);
assert.equal(fs.statSync(path.join(root,'dist/data/dependence-index.json')).size<10000,true);
for(const level of ['low','medium','high']){
 assert.deepEqual(matches('?dependence='+level).sort(),records.filter(c=>c.gameplay.teammate_dependence.rating===level).map(c=>c.id).sort());
 for(const role of ['top','jungle','mid','bottom','support']){
  const expected=records.filter(c=>c.gameplay.teammate_dependence.rating===level&&c.gameplay.teammate_dependence.role===role&&c.gameplay.positions.client.includes(role));
  assert.deepEqual(matches(`?dependence=${level}&position=${role}`).sort(),expected.map(c=>c.id).sort());
  for(const tag of Object.keys(catalog.team_contributions)){
   assert.deepEqual(matches(`?dependence=${level}&position=${role}&contribution=${tag}`).sort(),expected.filter(c=>c.gameplay.team_contributions.tags.includes(tag)&&c.gameplay.team_contributions.role===role).map(c=>c.id).sort());
  }
 }
}
assert(matches('?dependence=high&position=support').includes('Pantheon'));
assert(!matches('?dependence=high&position=top').includes('Pantheon'));
assert.equal(matches('?dependence=mid').length,173);
assert(matches('?dependence=low&pattern=pick&q=Ahri').includes('Ahri'));
// Missing information is excluded by a selected level, never defaulted to Medium.
delete index.Ahri;
assert(!matches('?dependence=low').includes('Ahri'));
assert(!matches('?dependence=medium').includes('Ahri'));
assert(matches('').includes('Ahri'));
for(const id of ['Malphite','Kayn','Locke','AurelionSol']){
 context.champion=records.find(c=>c.id===id);
 const p=context.champion.gameplay.teammate_dependence;
 const html=vm.runInContext('teammateDependenceMarkup(champion)',context);
 assert(html.includes('Dependence on teammates'));
 assert(html.includes(p.rationale));
 if(p.condition)assert(html.includes(p.condition));
 for(const note of p.context_notes)assert(html.includes(note));
 assert(html.includes(p.confidence+' confidence'));
 assert(html.includes(p.evidence[0].source_url));
}
context.champion={gameplay:{}};
assert.equal(vm.runInContext('teammateDependenceMarkup(champion)',context),'');
context.champion=JSON.parse(JSON.stringify(records[0]));
context.champion.gameplay.teammate_dependence.rationale='<script>bad()</script>';
assert(vm.runInContext('teammateDependenceMarkup(champion)',context).includes('&lt;script&gt;'));
const html=fs.readFileSync(path.join(root,'web/index.html'),'utf8');
assert(html.includes('id="dependence-filter"'));assert(html.includes('id="dependence-filter-note"'));
assert(source.includes("['#dependence-filter','dependence']"));
assert(source.includes("fetch('data/dependence-index.json')"));
console.log('PASS: 173 dependence profiles, all level/role/contribution filters, combined combat search, missing data, conditions, confidence and escaped markup.');
