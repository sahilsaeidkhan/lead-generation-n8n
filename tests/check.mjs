import { readFileSync, readdirSync } from 'node:fs';
import assert from 'node:assert/strict';

const dir = new URL('../workflow/', import.meta.url);
const files = readdirSync(dir).filter(file => file.endsWith('.json'));
assert.equal(files.length, 1);
const workflow = JSON.parse(readFileSync(new URL(files[0], dir), 'utf8'));
const nodes = new Map(workflow.nodes.map(node => [node.name, node]));
assert.equal(nodes.size, workflow.nodes.length);
assert.equal(workflow.active, false);
assert.equal(nodes.get('Run daily (optional)').disabled, true);
for (const node of nodes.values()) {
  assert.ok(!node.credentials, 'Remove credential bindings before publishing');
  if (node.type === 'n8n-nodes-base.code') {
    new Function(node.parameters.jsCode);
  }
}
for (const [source, links] of Object.entries(workflow.connections)) {
  assert.ok(nodes.has(source), source);
  for (const link of links.main.flat()) assert.ok(nodes.has(link.node), link.node);
}
const config = nodes.get('Config — edit me').parameters.assignments.assignments;
assert.equal(config.find(field => field.name === 'spreadsheet_url').value,
  'PASTE_GOOGLE_SHEET_URL_HERE');
const save = nodes.get('Save new leads to Google Sheet');
assert.equal(save.parameters.operation, 'append');
assert.equal(save.parameters.options.cellFormat, 'RAW');
assert.equal(nodes.get('Read existing leads from sheet').onError, 'stopWorkflow');
assert.deepEqual(workflow.connections['Any new leads?'].main[1].map(e => e.node), ['Run summary']);
console.log('Workflow structure, JavaScript syntax and export defaults passed.');
