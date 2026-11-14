const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const scope = {window:{}};
vm.createContext(scope);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../public/engagement.js'),'utf8'),scope);
const ui = scope.window.GreenShiftEngagement;
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

test('missing progress is an unavailable state rather than a fabricated zero',()=>{
  const html=ui.card(null,esc);
  assert.match(html,/could not load/);
  assert.doesNotMatch(html,/0 XP|LEVEL 1/);
  assert.match(html,/refresh-progress/);
});
test('participation card escapes server text and bounds native progress',()=>{
  const html=ui.card({total_points:30,level:{number:2,name:'<script>unsafe</script>',progress_percent:900,next_threshold:75,points_to_next:45}},esc);
  assert.match(html,/30 XP/);
  assert.match(html,/value="100"/);
  assert.ok(!html.includes('<script>'));
  assert.match(html,/Not measured waste diversion/);
});
test('challenges link to actual journeys and identify UTC and rewarded scope',()=>{
  const html=ui.challenges({challenges:[{id:'evidence',title:'Add evidence',current:1,target:3,points_per_action:3,completed:false}]},esc);
  assert.match(html,/href="#community"/);
  assert.match(html,/UTC DAILY/);
  assert.match(html,/1 \/ 3 rewarded today/);
  assert.match(html,/reward-rules/);
});
test('profile distinguishes history and private recognition and never invents identity',()=>{
  const html=ui.profile({heading:(a,b)=>a+b,esc,state:{progress:{total_points:5,level:{number:1,name:'Seed'},badges:[{title:'<img onerror=bad>',earned:true}]},activity:{summary:{scans:2,disposals:1,reports:1}}}});
  assert.match(html,/not a verified resident identity/);
  assert.match(html,/not backfilled/);
  assert.match(html,/profile-privacy/);
  assert.ok(!html.includes('<img onerror'));
});
test('owned report controls escape content, distinguish unavailable, and cannot withdraw twice',()=>{
  const unavailable=ui.contributions({esc,state:{myReports:null}});
  assert.match(unavailable,/could not load/);
  const html=ui.contributions({esc,state:{myReports:[{id:'owned1',title:'<script>private</script>',category:'dumping',status:'reported',withdrawn:false},{id:'owned2',title:'Withdrawn report',category:'pollution',withdrawn:true}]}});
  assert.ok(!html.includes('<script>'));
  assert.match(html,/data-id="owned1"/);
  assert.doesNotMatch(html,/data-id="owned2"/);
  assert.match(html,/not permanent deletion/);
  assert.match(html,/Earned points remain/);
});
