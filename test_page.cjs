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
const grouped = ['1-001','1-003','2-001'].map(zip);
assert.match(audit(grouped,'1:3,2:1'),/Group 1: Missing \(1\): 2\nGroup 2: All 1/);
assert.match(audit(grouped,'1:3,2:1,3:5'),/Group 3: missing entire group/);
assert.match(audit(grouped,'1:3'),/Group 2: unexpected/);
assert.match(audit(grouped,''),/cannot be confirmed/);
assert.doesNotMatch(audit(grouped,''),/All /);
assert.match(audit([zip('1-001'),zip('2-001')],'1:1, 2:1'),/Group 1: All 1.*\nGroup 2: All 1/);
assert.match(audit([zip('1-001'),zip('1-001 (1)')],'1:1'),/Duplicate/);
assert.match(audit([{...zip('1-001'),size:0}],'1:1'),/No recognized/);
assert.match(audit([zip('100001-001')],'1:1'),/Invalid/);
assert.match(audit(grouped,'1:99999,2:3'),/exceeds/);
for(const bad of ['5','1:1,01:2','2:0','1:3,','3.5'])assert.match(audit(grouped,bad),/pairs/);
assert.match(audit([zip('1-001'),{...zip('2-002'),name:zip('2-002').name.replace('2026','2025')}],''),/Multiple exports/);
const dom = {files:{files:grouped},total:{value:'1:3,2:1'},result:{},check:{},demo:{}};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:k=>dom[k]}});
dom.check.onclick();
assert.match(dom.result.textContent,/Group 1: Missing/);
dom.total.oninput();
assert.equal(dom.result.textContent,'');
dom.demo.onclick();
assert.match(dom.result.textContent,/Missing \(2\): 2, 5/);
assert.match(html,/default-src 'none'/);
