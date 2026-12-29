// Syntax-check every n8n Code node (wrapped in an async function, as n8n does).
const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '..', 'workflows');
let bad = 0;
for (const dir of fs.readdirSync(root)) {
  const file = path.join(root, dir, 'workflow.json');
  if (!fs.existsSync(file)) continue;
  const wf = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const n of wf.nodes) {
    if (n.type !== 'n8n-nodes-base.code') continue;
    const code = n.parameters.jsCode || '';
    try {
      new Function(`return (async function() {\n${code}\n});`);
    } catch (e) {
      bad++;
      console.log(`[FAIL] ${dir} / ${n.name}: ${e.message}`);
    }
  }
  console.log(`[ok]   ${dir}`);
}
process.exit(bad ? 1 : 0);
