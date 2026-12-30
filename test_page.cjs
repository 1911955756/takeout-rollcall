const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const html = fs.readFileSync(__dirname+'/docs/index.html','utf8');
const {audit} = vm.runInNewContext(html.split('<script>')[1].split('const el=')[0]+';({audit})');
const zip = n => ({name:'takeout-20260607T000000Z-'+n+'.zip',size:50});
assert.match(audit([zip('001')],'1'),/^All 1/);
assert.match(audit([zip('001'),zip('003')],'3'),/Missing \(1\): 2/);
for (const n of ['1-001','2-001 (1)','12-999']) {
  assert.match(audit([zip(n)],''),/Grouped ZIP/);
  assert.match(audit([zip('001'),zip(n)],'1'),/not checked/);
}
assert.match(html,/download\/v0\.1\.0\/series_check\.py/);
const form = fs.readFileSync(__dirname+'/.github/ISSUE_TEMPLATE/scan.yml','utf8');
for (const page of [html, fs.readFileSync(__dirname+'/README.md','utf8')])
  assert.ok(page.includes('https://github.com/1911955756/takeout-rollcall/issues/new?template=scan.yml'));
assert.equal((form.match(/type: dropdown/g)||[]).length,3);
assert.doesNotMatch(form,/type: (textarea|input)/);
