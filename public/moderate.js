'use strict';
(() => {
  const $ = id => document.getElementById(id);
  let credential = '', reports = [];
  const statuses = ['reported', 'under-review', 'corroborated', 'resolved', 'disputed', 'duplicate'];
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  async function request(path, data) {
    const response = await fetch(path, {method: data ? 'POST' : 'GET', headers: {'Authorization': `Bearer ${credential}`, ...(data ? {'Content-Type': 'application/json'} : {})}, ...(data ? {body: JSON.stringify(data)} : {}), cache: 'no-store'});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Request failed.');
    return result;
  }
  function photo(parent, image) {
    if (!/^data:image\/(jpeg|png|webp);base64,/.test(image || '')) return;
    const img = element('img'); img.src = image; img.alt = 'Community-submitted evidence; not independently verified'; img.loading = 'lazy'; parent.append(img);
  }
  function render() {
    $('reports').replaceChildren();
    const items = reports.filter(r => !$('filter').value || r.status === $('filter').value);
    if (!items.length) $('reports').append(element('p', 'No reports match this queue.'));
    for (const r of items) {
      const card = element('article'); card.append(element('h2', r.title), element('p', `${r.category} · ${r.status} · ${r.votes} supporters`, 'metadata'), element('p', r.description), element('p', `Reported ${r.created_at} · ${r.lat}, ${r.lon}`, 'metadata'));
      photo(card, r.image);
      if (r.status_note) card.append(element('p', `Latest review: ${r.status_note}`));
      const evidence = element('details'); evidence.append(element('summary', `Review ${r.evidence.length} evidence additions`));
      for (const item of r.evidence) { const block = element('div', undefined, 'evidence'); block.append(element('p', item.description), element('p', item.created_at, 'metadata')); photo(block, item.image); evidence.append(block); }
      card.append(evidence);
      if(r.withdrawn){card.append(element('p','Withdrawn by the author. Retained for protected review; public content and status changes are unavailable.'));$('reports').append(card);continue;}
      const form = element('form'), label = element('label', 'Review decision'), select = element('select');
      select.setAttribute('aria-label', `Review decision for ${r.title}`);
      for (const status of statuses) {const option = element('option', status); option.value = status; select.append(option);} select.value = r.status; label.append(select);
      const noteLabel = element('label', 'Reason and evidence checked (public)'), note = element('textarea'); note.required = true; note.minLength = 10; note.maxLength = 1000; note.placeholder = 'Explain what you checked. For resolution, record observable follow-up; do not infer it from votes.'; noteLabel.append(note);
      const submit = element('button', 'Save review & notify followers'); form.append(label, noteLabel, submit);
      form.addEventListener('submit', async event => {event.preventDefault(); submit.disabled = true; try {await request(`/api/reports/${r.id}/status`, {status: select.value, note: note.value}); await load(); $('message').textContent = 'Review saved. Followers receive an in-app update subject to their preferences.';} catch(error) {$('message').textContent = error.message;} finally {submit.disabled = false;}});
      card.append(form); $('reports').append(card);
    }
  }
  async function load() {
    const data = await request('/api/moderation'); reports = data.reports; $('scope').textContent = data.scope;
    $('audit').replaceChildren();
    for (const row of data.audit) {const block = element('div', undefined, 'history'); block.append(element('strong', `${row.previous_status} → ${row.status}`), element('p', row.note), element('p', `${row.created_at} · report ${row.report_id}`, 'metadata')); $('audit').append(block);}
    if (!data.audit.length) $('audit').append(element('p', 'No review decisions recorded yet.'));
    $('desk').hidden = false; $('access').hidden = true; render();
  }
  $('login').addEventListener('submit', async event => {event.preventDefault(); credential = $('token').value; $('token').value = ''; try {await load(); $('message').textContent = 'Review desk unlocked.';} catch(error) {credential = ''; $('message').textContent = error.message;}});
  $('lock').addEventListener('click', () => {credential = ''; reports = []; $('reports').replaceChildren(); $('audit').replaceChildren(); $('desk').hidden = true; $('access').hidden = false; $('message').textContent = 'Desk locked. Credential cleared.'; $('token').focus();});
  $('refresh').addEventListener('click', () => load().catch(error => {$('message').textContent = error.message;}));
  $('filter').addEventListener('change', render);
})();
