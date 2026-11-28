const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');
const {setImmediate: settle} = require('node:timers/promises');

const script = fs.readFileSync('static/js/zebra-fields.js', 'utf8');
const summary = {history: {
  rows: [{session: '2026-11-27', close: 210, fields: {close: {source: 'IRESS'}}}],
  fields: {close: 600}, technical: {}, benchmark: {}
}, row_limit: 600};
const volume = {cached_as_of: '2026-11-28', volume_reconciliation: {
  latest_disagreement: {session: '2026-11-27', observations: [{source: 'SHAREDATA', value: 120}]},
  pairs: [], volume_rule_sensitivity: {}
}};

function inspect() {
  const nodes = new Map();
  function element() {
    return {children: [], textContent: '',
      prepend(child) { this.children.unshift(child); },
      append(child) { this.children.push(child); },
      replaceChildren(...children) { this.children = children; this.textContent = ''; },
      querySelector(selector) { return nodes.get(selector); },
      addEventListener(type, listener) { this[type] = listener; }
    };
  }
  for (const id of ['technical-view', 'zebra-field-result', 'zebra-field-load', 'zebra-field-symbol']) {
    nodes.set('#' + id, element());
  }
  nodes.get('#zebra-field-symbol').value = 'SASOL';
  const requests = new Map();
  const fetch = url => new Promise(resolve => {
    const key = url.split('view=')[1];
    if (!requests.has(key)) requests.set(key, []);
    requests.get(key).push(resolve);
  });
  const document = {querySelector: selector => nodes.get(selector), createElement: element};
  vm.runInNewContext(script, {document, fetch, AbortSignal, DOMException, performance,
    setTimeout: callback => { callback(); return 0; }});
  const done = nodes.get('#zebra-field-load').click();
  const [volumeOut, historyOut] = nodes.get('#zebra-field-result').children;
  return {volumeOut, historyOut, done, reply(view, data, ok = true) {
    const resolve = requests.get(view)?.shift();
    assert.ok(resolve, 'expected pending ' + view + ' request');
    resolve({ok, json: async () => data});
  }};
}

for (const first of ['summary', 'volume']) {
  test('Renders both Zebra reads when ' + first + ' finishes first', async () => {
    const panel = inspect();
    panel.reply(first, first === 'summary' ? summary : volume);
    await settle();
    if (first === 'summary') assert.match(panel.volumeOut.textContent, /Loading/);
    panel.reply(first === 'summary' ? 'volume' : 'summary', first === 'summary' ? volume : summary);
    await panel.done;
    await settle();
    assert.match(panel.historyOut.children[0].textContent, /SASOL · 2026-11-27 · close 210/);
    const [details] = panel.volumeOut.children;
    assert.equal(details.children[0].textContent, 'Daily volume reconciliation');
    assert.ok(details.children.some(node => node.textContent.includes('SHAREDATA · 120 shares')));
  });
}

test('A bounded summary timeout is joined on retry', async () => {
  const panel = inspect();
  panel.reply('summary', {state: 'READ_TIMED_OUT'}, false);
  await settle();
  panel.reply('summary', summary);
  panel.reply('volume', volume);
  await panel.done;
  await settle();
  assert.match(panel.historyOut.children[0].textContent, /SASOL · 2026-11-27 · close 210/);
  assert.equal(panel.volumeOut.children[0].children[0].textContent, 'Daily volume reconciliation');
});

test('A slow volume read is retried and does not hide the summary', async () => {
  const panel = inspect();
  panel.reply('summary', summary);
  await panel.done;
  panel.reply('volume', {state: 'READ_TIMED_OUT'}, false);
  await settle();
  panel.reply('volume', volume);
  await settle();
  assert.equal(panel.volumeOut.children[0].children[0].textContent, 'Daily volume reconciliation');
  assert.ok(panel.volumeOut.children[0].children.some(node => node.textContent.includes('SHAREDATA · 120 shares')));
  assert.match(panel.historyOut.children[0].textContent, /close 210/);
});
