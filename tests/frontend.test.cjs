const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');

// Executes the real renderers, with startup/network/DOM integration intentionally
// excluded. These are contract/security unit checks, not browser/layout tests.
function loadRenderers(storage = {}, fetchImpl) {
  const elements = new Map();
  const node = selector => {
    if (!elements.has(selector)) elements.set(selector, {
      innerHTML: '', textContent: '', hidden: false, value: '', open: false,
      classList: { add() {}, remove() {}, toggle() {} },
      addEventListener() {}, setAttribute() {}, removeAttribute() {},
      close() {}, showModal() {}, focus() {},
    });
    return elements.get(selector);
  };
  const source = fs.readFileSync(path.join(__dirname, '..', 'public', 'app.js'), 'utf8');
  const startup = /locationLabel\(\);await api\('\/api\/session'\)\.catch\(e=>toast\(e\.message\)\);await refresh\(\);render\(\);/;
  assert.match(source, startup, 'Update test harness if application startup changes');
  const script = source.replace(startup, '') + '\n;globalThis.__hooks={state,environmentContent,reportCard,renderSources,showResult,loadEnvironment,loadDisposal,classify,scan,loadModelEvidence};';
  const sandbox = {
    console, Date, Math, JSON, Number, String, Object, Array, Promise, URL,
    setTimeout, clearTimeout,
    localStorage: { getItem: key => storage[key] ?? null, setItem() {} },
    document: { documentElement: {dataset:{}}, contains: element => [...elements.values()].includes(element), querySelector: node, querySelectorAll: () => [], addEventListener() {} },
    window: { addEventListener() {} },
    location: { hash: '' },
    navigator: {},
    fetch: fetchImpl || (async () => { throw new Error('Network intentionally excluded from renderer tests'); }),
  };
  vm.createContext(sandbox);
  vm.runInContext(script, sandbox, { filename: 'public/app.js' });
  sandbox.__hooks.state.location = { name: 'Test location', lat: 25.5, lon: 84.8 };
  return { ...sandbox.__hooks, elements };
}

function dates() {
  const today = new Date();
  const yesterday = new Date(today.getTime() - 86400000);
  const tomorrow = new Date(today.getTime() + 86400000);
  return [yesterday, today, tomorrow].map(d => d.toISOString().slice(0, 10));
}

test('environment renderer consumes nested provider data rather than wrapper fields', () => {
  const { environmentContent } = loadRenderers();
  const [, today] = dates();
  const html = environmentContent({
    weather: { available: true, data: { current: { temperature_2m: 29.7, wind_speed_10m: 12.4 }, daily: { time: [today], precipitation_sum: [6.2] } } },
    air: { available: true, data: { current: { us_aqi: 83, pm2_5: 18.3 } } },
    river: { available: true, data: { daily: { time: [today], river_discharge: [123.4] } } },
  });
  for (const measured of ['29.7', '12.4', '6.2', '83', '18.3', '123.4']) assert.ok(html.includes(measured), `${measured} should render`);
  assert.ok(html.includes('not Indian AQI'));
  assert.ok(html.includes('not a street-flood') || html.includes('cannot determine street flooding'));
});

test('forecast rainfall and peak river discharge exclude historical days', () => {
  const { environmentContent } = loadRenderers();
  const [yesterday, today, tomorrow] = dates();
  const html = environmentContent({
    weather: { data: { daily: { time: [yesterday, today, tomorrow], precipitation_sum: [9876, 6.2, 7.3] } } },
    river: { data: { daily: { time: [yesterday, today, tomorrow], river_discharge: [987654, 123.4, 456.7] } } },
  });
  assert.ok(!html.includes('9876'), 'Past rainfall and discharge must not be labeled forecast');
  assert.ok(html.includes('456.7'), 'Forecast river maximum must use only current/future values');
  assert.ok(!html.includes(yesterday + ':'));
});

test('provider failures remain explicit and do not become fabricated readings', () => {
  const { environmentContent } = loadRenderers();
  const html = environmentContent({
    weather: { available: false, error: '<script>weather</script>' },
    air: { available: false, error: 'Air service unavailable' },
    river: { available: false, error: 'River service unavailable' },
  });
  assert.ok(html.includes('No readings have been substituted'));
  assert.ok(html.includes('&lt;script&gt;weather&lt;/script&gt;'));
  assert.ok(!html.includes('<script>weather</script>'));
  assert.ok(html.includes('River forecast unavailable'));
});

test('community report title, description and image attributes cannot break out of HTML context', () => {
  const { reportCard } = loadRenderers();
  const html = reportCard({
    id: 'r-1', title: '<img src=x onerror=alert(1)>',
    description: '<script>alert(2)</script>',
    image: 'x" onerror="alert(3)', category: 'dumping', status: 'Reported',
    lat: 25.5, lon: 84.8, votes: 1, created_at: '2026-11-13T00:00:00Z',
    evidence: [{ description: '<svg/onload=alert(4)>', image: 'y" onload="alert(5)' }],
  });
  assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;'));
  assert.ok(html.includes('&lt;script&gt;alert(2)&lt;/script&gt;'));
  assert.ok(html.includes('src="x&quot; onerror=&quot;alert(3)"'));
  assert.ok(!html.includes('src="x" onerror="alert(3)'));
  assert.ok(!html.includes('<svg/onload=alert(4)>'));
  assert.ok(!html.includes('src="y" onload="alert(5)'));
});

test('source rendering permits only HTTP(S) links and escapes labels', () => {
  const { renderSources } = loadRenderers();
  const html = renderSources([
    { title: '<b>Official guidance</b>', url: 'https://example.org/?x="quoted"' },
    { title: 'Unsafe protocol', url: 'javascript:alert(1)' },
  ]);
  assert.ok(html.includes('&lt;b&gt;Official guidance&lt;/b&gt;'));
  assert.ok(html.includes('x=&quot;quoted&quot;'));
  assert.ok(html.includes('Unsafe protocol'));
  assert.ok(!html.includes('href="javascript:'));
});

test('manual guidance renders actual advice and source attribution without model claims', () => {
  const { showResult, elements } = loadRenderers();
  showResult({
    manual: true, available: true, material: 'battery',
    advice: ['Keep separate from ordinary waste.', 'Use a dedicated collection channel.'],
    sources: [{ title: 'National baseline', url: 'https://www.pib.gov.in/' }],
  });
  const html = elements.get('#scan-result').innerHTML;
  assert.ok(html.includes('USER-SELECTED MATERIAL'));
  assert.ok(html.includes('Keep separate from ordinary waste.'));
  assert.ok(html.includes('Use a dedicated collection channel.'));
  assert.ok(html.includes('National baseline'));
  assert.ok(html.includes('does not establish collected weight'));
});

test('unavailable model displays no predicted material or made-up alternatives', () => {
  const { showResult, elements } = loadRenderers();
  showResult({ available: false, material: null, alternatives: [], message: 'Model files are absent.' });
  const html = elements.get('#scan-result').innerHTML;
  assert.ok(html.includes('MODEL NOT CONNECTED'));
  assert.ok(html.includes('Model files are absent.'));
  assert.ok(!html.includes('Other possibilities:'));
  assert.ok(!html.includes('I completed a disposal action'));
});

function delayedNetwork() {
  const pending=[];
  return {pending, fetch: () => new Promise((resolve,reject) => pending.push({
    respond: data => resolve({ok:true,json:async()=>data}), reject,
  }))};
}

test('environment ignores an older location response even when it arrives last', async () => {
  const network=delayedNetwork();
  const {state,loadEnvironment,elements}=loadRenderers({},network.fetch);
  const old=loadEnvironment();
  state.location={name:'New location',lat:10,lon:20};
  const latest=loadEnvironment();
  network.pending[1].respond({marker:'latest',weather:{available:false,error:'Latest location'}});
  await latest;
  const html=elements.get('#environment-data').innerHTML;
  network.pending[0].respond({marker:'old',weather:{available:false,error:'Wrong location'}});
  await old;
  assert.equal(state.environment.marker,'latest');
  assert.equal(elements.get('#environment-data').innerHTML,html);
});

test('disposal ignores a stale failure after a new location succeeds', async () => {
  const network=delayedNetwork();
  const {state,loadDisposal,elements}=loadRenderers({},network.fetch);
  const old=loadDisposal();
  state.location={name:'New location',lat:10,lon:20};
  const latest=loadDisposal();
  network.pending[1].respond({places:[{name:'New collection point',lat:10,lon:20}]});
  await latest;
  network.pending[0].reject(new Error('Old failure'));
  await old;
  assert.match(elements.get('#disposal-data').innerHTML,/New collection point/);
  assert.doesNotMatch(elements.get('#disposal-data').innerHTML,/Old failure/);
});

test('refreshing environment ignores an earlier request for the same location', async () => {
  const network=delayedNetwork();
  const {state,loadEnvironment}=loadRenderers({},network.fetch);
  const old=loadEnvironment(),latest=loadEnvironment();
  network.pending[1].respond({marker:'latest'});await latest;
  network.pending[0].respond({marker:'old'});await old;
  assert.equal(state.environment.marker,'latest');
});

test('scanner keeps its experimental warning without legacy checkpoint metrics', () => {
  const {scan}=loadRenderers();
  assert.match(scan(),/Experimental recognition/);
  assert.doesNotMatch(scan(),/45%|18 of 40/);
});

test('scan evidence labels represented classes and distinguishes disabled inference', async () => {
  const network=delayedNetwork();
  const {loadModelEvidence,elements}=loadRenderers({},network.fetch);
  const pending=loadModelEvidence();
  network.pending[0].respond({enabled:false,evaluations:[{kind:'source-distinct external',n:40,accuracy:.45,macroF1RepresentedClasses:.403,representedClasses:5},{kind:'whole-photo convenience holdout',n:100,accuracy:.49,macroF1RepresentedClasses:.50046,representedClasses:5}]});
  await pending;
  const text=elements.get('#model-evidence').textContent;
  assert.match(text,/source-distinct external: n=40, accuracy 45.0%, macro F1 0.403 across 5 represented classes/);
  assert.match(text,/whole-photo convenience holdout: n=100, accuracy 49.0%/);
  assert.match(text,/not browser-prepared uploads/);
  assert.match(text,/inference disabled/);
  assert.match(text,/Not a correctness probability/);
});

test('scan evidence cannot write into a new scan view after navigation', async () => {
  const network=delayedNetwork();
  const {loadModelEvidence,elements}=loadRenderers({},network.fetch);
  const pending=loadModelEvidence();
  const old=elements.get('#model-evidence');
  elements.set('#model-evidence',{textContent:'New scan'});
  network.pending[0].respond({evaluations:[]});await pending;
  assert.equal(old.textContent,'');
  assert.equal(elements.get('#model-evidence').textContent,'New scan');
});


test('missing today is not replaced by tomorrow rainfall',()=>{
 const {environmentContent}=loadRenderers();
 const [, , tomorrow]=dates();
 const html=environmentContent({weather:{data:{daily:{time:[tomorrow],precipitation_sum:[99]}}}});
 const card=html.slice(html.indexOf('Rainfall today'),html.indexOf('Rainfall today')+200);
 assert.match(card,/—/);
 assert.doesNotMatch(card,/>99</);
});
