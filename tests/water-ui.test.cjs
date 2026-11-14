const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const test = require('node:test');
function workspace(){const context={window:{},Number,Math,JSON,Date,Array,Object,URL,Blob,setTimeout};vm.createContext(context);vm.runInContext(fs.readFileSync(path.join(__dirname,'../public/water.js'),'utf8'),context);return context.window.GreenShiftWater;}
test('scenario converts mm over square kilometres to cubic metres',()=>{const result=workspace().scenarioMath(50,1,.5,10000);assert.equal(result.precipitation,50000);assert.equal(result.runoff,25000);assert.equal(result.unretained,15000)});
test('scenario does not manufacture negative surplus or flood probability',()=>{const result=workspace().scenarioMath(10,1,.2,10000);assert.equal(result.unretained,0);assert.equal('probability' in result,false);assert.equal('severity' in result,false)});
test('scenario rejects invalid or out of range assumptions',()=>{for(const args of [[-1,1,.5,0],[301,1,.5,0],[20,0,.5,0],[20,1,1.1,0],[20,1,.5,-1],[NaN,1,.5,0]])assert.equal(workspace().scenarioMath(...args),null)});
test('unavailable brief is clearly unavailable in both supported languages',()=>{const app=workspace();app.page({heading:()=>'',esc:x=>String(x??''),state:{location:null}});assert.match(app.summary('en'),/data unavailable/);assert.match(app.summary('en'),/not an official warning/);assert.match(app.summary('hi'),/उपलब्ध नहीं/);assert.match(app.summary('hi'),/आधिकारिक चेतावनी नहीं/)});
