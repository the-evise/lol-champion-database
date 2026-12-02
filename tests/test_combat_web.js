'use strict';
// Exercise the shipped filter and markup functions without browser dependencies.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const read = file => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
const records = read('data/champions.json');
const taxonomy = read('data/combat_pattern_taxonomy.json').tags;
const data = records.map(c => ({
 id:c.id, name:c.name, title:c.title, themes:[], region_name:'', region:c.lore.region,
 positions:c.gameplay.positions.client, classes:c.gameplay.classes_data_dragon,
 subclasses:c.gameplay.subclasses_wiki, difficulty:c.gameplay.ratings.difficulty,
 combat_tags:c.gameplay.combat_patterns.tags, combat_role:c.gameplay.combat_patterns.role
}));
const source = fs.readFileSync(path.join(root,'web/app.js'),'utf8');
const context = vm.createContext({URLSearchParams, location:{search:'',hash:''}});
vm.runInContext(source.slice(0,source.indexOf("document.addEventListener('click'")), context);
context.testData = data;
context.testTaxonomy = taxonomy;
vm.runInContext('catalog=testData;combatTaxonomy=testTaxonomy;', context);
function matches(query) {
 context.location.search = query;
 vm.runInContext('readState()', context);
 return JSON.parse(vm.runInContext('JSON.stringify(filtered().map(c=>c.id))', context));
}
assert.equal(matches('').length,records.length);
for (const tag of Object.keys(taxonomy)) {
 assert.deepEqual(matches('?pattern='+tag).sort(),data.filter(c=>c.combat_tags.includes(tag)).map(c=>c.id).sort());
 for(const role of ['top','jungle','mid','bottom','support']) {
  assert.deepEqual(matches('?pattern='+tag+'&position='+role).sort(),data.filter(c=>c.combat_tags.includes(tag)&&c.positions.includes(role)&&c.combat_role===role).map(c=>c.id).sort());
 }
}
assert(!matches('?pattern=pick&position=top').includes('Pantheon'));
assert(matches('?pattern=pick&position=support').includes('Pantheon'));
assert.equal(matches('?pattern=unknown').length,records.length);
assert(matches('?q=extended%20fights').includes('Jinx'));
context.champion = records.find(c=>c.id==='Kayn');
const markup = vm.runInContext('combatPatternMarkup(champion)',context);
assert(markup.includes('Shadow Assassin form.'));
assert(markup.includes('Darkin / Rhaast form.'));
assert.equal((markup.match(/class="combat-card"/g)||[]).length,3);
assert(markup.includes('https://mobalytics.gg/lol/champions/kayn/guide'));
context.champion = {gameplay:{}};
assert.equal(vm.runInContext('combatPatternMarkup(champion)',context),'');
console.log('PASS: all combat/role filter combinations, unknown tags, readable search, sources and conditional markup.');
