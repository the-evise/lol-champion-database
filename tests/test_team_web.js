'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const read = file => JSON.parse(fs.readFileSync(path.join(root,file),'utf8'));
const records = read('data/champions.json');
const team = read('data/team_contribution_taxonomy.json').tags;
const combat = read('data/combat_pattern_taxonomy.json').tags;
const data = records.map(c=>({id:c.id,name:c.name,title:c.title,themes:[],region_name:'',region:c.lore.region,
 positions:c.gameplay.positions.client,classes:c.gameplay.classes_data_dragon,subclasses:c.gameplay.subclasses_wiki,
 difficulty:c.gameplay.ratings.difficulty,combat_tags:c.gameplay.combat_patterns.tags,combat_role:c.gameplay.combat_patterns.role,
 team_tags:c.gameplay.team_contributions.tags,
 ...(c.gameplay.team_contributions.role===c.gameplay.combat_patterns.role?{}:{team_role:c.gameplay.team_contributions.role})}));
const source = fs.readFileSync(path.join(root,'web/app.js'),'utf8');
const context = vm.createContext({URLSearchParams,location:{search:'',hash:''}});
vm.runInContext(source.slice(0,source.indexOf("document.addEventListener('click'")),context);
context.testData=data;context.teamLabels=team;context.combatLabels=combat;
vm.runInContext('catalog=testData;teamTaxonomy=teamLabels;combatTaxonomy=combatLabels;',context);
function matches(query){context.location.search=query;vm.runInContext('readState()',context);return JSON.parse(vm.runInContext('JSON.stringify(filtered().map(c=>c.id))',context));}
assert.equal(matches('').length,records.length);
for(const tag of Object.keys(team)){
 assert.deepEqual(matches('?contribution='+tag).sort(),data.filter(c=>c.team_tags.includes(tag)).map(c=>c.id).sort());
 for(const role of ['top','jungle','mid','bottom','support']){
  assert.deepEqual(matches('?contribution='+tag+'&position='+role).sort(),data.filter(c=>c.team_tags.includes(tag)&&c.positions.includes(role)&&(c.team_role||c.combat_role)===role).map(c=>c.id).sort());
 }
}
assert(!matches('?contribution=pick_setup&position=top').includes('Pantheon'));
assert(matches('?contribution=pick_setup&position=support').includes('Pantheon'));
assert.equal(matches('?contribution=unknown').length,records.length);
assert(matches('?q=side-lane%20pressure').includes('Yorick'));
// Explicit differing team-role metadata must override the compact shared-role fallback.
const pantheon=data.find(c=>c.id==='Pantheon');pantheon.team_role='top';
assert(matches('?contribution=pick_setup&position=top').includes('Pantheon'));
assert(!matches('?contribution=pick_setup&pattern=pick&position=top').includes('Pantheon'));
delete pantheon.team_role;
context.champion=records.find(c=>c.id==='Kayn');
const markup=vm.runInContext('teamContributionMarkup(champion)',context);
assert(markup.includes('Shadow Assassin form.'));assert(markup.includes('Darkin / Rhaast form.'));
assert.equal((markup.match(/class="combat-card team-card"/g)||[]).length,4);
context.champion=records.find(c=>c.id==='Nunu');
assert(vm.runInContext('teamContributionMarkup(champion)',context).includes('Kit-based objective finishing tool'));
context.champion={gameplay:{}};assert.equal(vm.runInContext('teamContributionMarkup(champion)',context),'');
console.log('PASS: all team/role filters, combined combat filters, compact role fallback, conditions, objective mechanisms and markup.');
